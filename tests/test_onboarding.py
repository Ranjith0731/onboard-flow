from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from onboardflow.adapters.database import Database
from onboardflow.adapters.http_target import HttpTarget
from onboardflow.api.app import create_app
from onboardflow.config import Settings
from onboardflow.container import DEMO_PASSWORD, build_auth, build_onboarding
from onboardflow.demo_target import create_target
from onboardflow.domain.sheet import read_csv
from onboardflow.errors import NotWaiting, UpstreamError

SAMPLE = (Path(__file__).parent.parent / "samples" / "customers.csv").read_text()
MAPPING = {"customer_id": "Cust No", "name": "Full Name", "email": "E-mail Address", "phone": "Mobile",
           "signup_date": "Joined On", "plan": "Package"}


def flow_for(client, runs_db=":memory:"):
    return build_onboarding(Settings(runs_db=runs_db), target=HttpTarget(client, wait_seconds=0))


@pytest.fixture
def target():
    return TestClient(create_target(Database()))


def test_suggests_the_right_columns(target):
    waiting = flow_for(target).start(SAMPLE)
    assert {f: s["column"] for f, s in waiting["suggestion"].items()} == MAPPING


def test_nothing_is_loaded_before_a_person_confirms(target):
    assert flow_for(target).start(SAMPLE)["status"] == "waiting"
    assert target.get("/customers").json() == []


def test_loads_good_rows_and_explains_bad_ones(target):
    flow = flow_for(target)
    result = flow.confirm(flow.start(SAMPLE)["id"], MAPPING)
    assert result["created"] == 3
    assert [r["row"] for r in result["rejected"]] == [4, 5, 6, 7]
    assert len(result["rejected"][3]["problems"]) == 2  # bad date and unknown plan
    first = target.get("/customers").json()[0]
    assert (first["phone"], first["signup_date"], first["plan"]) == ("919876543210", "2025-03-15", "pro")


def test_loading_the_same_file_twice_makes_no_duplicates(target):
    flow = flow_for(target)
    flow.confirm(flow.start(SAMPLE)["id"], MAPPING)
    again = flow.confirm(flow.start(SAMPLE)["id"], MAPPING)
    assert (again["created"], again["updated"]) == (0, 3) and len(target.get("/customers").json()) == 3


def test_a_wrong_mapping_asks_again_with_the_reason(target):
    flow = flow_for(target)
    run = flow.start(SAMPLE)["id"]
    assert "plan" in flow.confirm(run, {k: v for k, v in MAPPING.items() if k != "plan"})["problem"]
    assert "Nope" in flow.confirm(run, {**MAPPING, "plan": "Nope"})["problem"]
    assert flow.confirm(run, MAPPING)["status"] == "done"


def test_a_person_can_fix_columns_the_tool_cannot_read(target):
    text = "a1,b2,c3,d4\n7,Asha,asha@example.com,pro\n"
    flow = flow_for(target)
    run = flow.start(text)
    assert len(run["suggestion"]) < 4
    assert flow.confirm(run["id"], {"customer_id": "a1", "name": "b2", "email": "c3", "plan": "d4"})["created"] == 1


def test_waiting_import_survives_a_restart(target, tmp_path):
    runs = str(tmp_path / "runs.db")
    run = flow_for(target, runs).start(SAMPLE)
    assert flow_for(target, runs).confirm(run["id"], MAPPING)["created"] == 3


def flaky_client(fail):
    """A target that drops the connection whenever `fail` says so."""
    real, calls = TestClient(create_target(Database())), []

    def handle(request):
        calls.append(request.url.path)
        if fail(len(calls)):
            raise httpx.ConnectError("dropped")
        reply = real.put(request.url.path, content=request.content, headers={"content-type": "application/json"})
        return httpx.Response(reply.status_code, json=reply.json())

    return real, httpx.Client(transport=httpx.MockTransport(handle), base_url="http://target")


def test_a_dropped_connection_is_retried():
    real, client = flaky_client(lambda call: call == 2)
    flow = flow_for(client)
    assert flow.confirm(flow.start(SAMPLE)["id"], MAPPING)["status"] == "done"
    assert len(real.get("/customers").json()) == 3


def test_a_failed_load_can_be_finished_later():
    down = [True]
    real, client = flaky_client(lambda call: down[0] and call > 1)
    flow = flow_for(client)
    run = flow.start(SAMPLE)["id"]
    with pytest.raises(UpstreamError):
        flow.confirm(run, MAPPING)
    assert flow.get(run)["status"] == "retry" and [i["id"] for i in flow.pending()] == [run]
    down[0] = False
    result = flow.confirm(run, MAPPING)
    assert (result["status"], result["created"], result["updated"]) == ("done", 2, 1)
    assert len(real.get("/customers").json()) == 3


def test_only_one_of_many_simultaneous_confirms_wins(target):
    flow = flow_for(target)
    run = flow.start(SAMPLE)["id"]

    def attempt(_):
        try:
            flow.confirm(run, MAPPING)
            return "won"
        except NotWaiting:
            return "refused"

    with ThreadPoolExecutor(8) as pool:
        assert sorted(pool.map(attempt, range(8))) == ["refused"] * 7 + ["won"]


@pytest.mark.parametrize("text", ["", "id,name\n", "id,id\n1,2\n"])
def test_unusable_files_are_refused(text):
    with pytest.raises(ValueError):
        read_csv(text)


def client_for(email: str | None = None, app=None):
    client = TestClient(app)
    if email:
        token = client.post("/auth/login", json={"email": email, "password": DEMO_PASSWORD}).json()["token"]
        client.headers["authorization"] = f"Bearer {token}"
    return client


def test_api(target):
    app = create_app(flow_for(target), build_auth(Settings(demo_users=True)))
    assert client_for(app=app).get("/imports").status_code == 401
    client = client_for("operator@example.com", app)
    run = client.post("/imports", content=SAMPLE).json()
    assert client.get("/imports").json()[0]["rows"] == 7
    assert client.get(f"/imports/{run['id']}").json()["suggestion"] == run["suggestion"]
    assert {"name": "plan", "required": True} in client.get("/fields").json()
    assert client.post(f"/imports/{run['id']}/mapping", json=MAPPING).json()["created"] == 3
    assert client.get("/imports").json() == []
    assert client.post(f"/imports/{run['id']}/mapping", json=MAPPING).status_code == 409
    assert client.post("/imports", content=b"\xff\xfe").status_code == 422
