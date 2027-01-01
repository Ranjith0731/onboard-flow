from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from onboardflow.service import Onboarding, read_csv
from onboardflow.target import create_target

SAMPLE = (Path(__file__).parent.parent / "samples" / "customers.csv").read_text()
MAPPING = {"customer_id": "Cust No", "name": "Full Name", "email": "E-mail Address", "phone": "Mobile",
           "signup_date": "Joined On", "plan": "Package"}


@pytest.fixture
def target():
    return TestClient(create_target())


def test_suggests_the_right_columns(target):
    waiting = Onboarding(target).start(SAMPLE)
    assert {f: s["column"] for f, s in waiting["suggestion"].items()} == MAPPING


def test_nothing_is_loaded_before_a_person_confirms(target):
    assert Onboarding(target).start(SAMPLE)["status"] == "waiting"
    assert target.get("/customers").json() == []


def test_loads_good_rows_and_explains_bad_ones(target):
    flow = Onboarding(target)
    result = flow.confirm(flow.start(SAMPLE)["id"], MAPPING)
    assert result["created"] == 3
    assert [r["row"] for r in result["rejected"]] == [4, 5, 6, 7]
    assert len(result["rejected"][3]["problems"]) == 2  # bad date and unknown plan
    first = target.get("/customers").json()[0]
    assert (first["phone"], first["signup_date"], first["plan"]) == ("919876543210", "2025-03-15", "pro")


def test_loading_the_same_file_twice_makes_no_duplicates(target):
    flow = Onboarding(target)
    flow.confirm(flow.start(SAMPLE)["id"], MAPPING)
    again = flow.confirm(flow.start(SAMPLE)["id"], MAPPING)
    assert (again["created"], again["updated"]) == (0, 3) and len(target.get("/customers").json()) == 3


def test_a_wrong_mapping_asks_again_with_the_reason(target):
    flow = Onboarding(target)
    run = flow.start(SAMPLE)["id"]
    assert "plan" in flow.confirm(run, {k: v for k, v in MAPPING.items() if k != "plan"})["problem"]
    assert "Nope" in flow.confirm(run, {**MAPPING, "plan": "Nope"})["problem"]
    assert flow.confirm(run, MAPPING)["status"] == "done"


def test_a_person_can_fix_columns_the_tool_cannot_read(target):
    text = "a1,b2,c3,d4\n7,Asha,asha@example.com,pro\n"
    flow = Onboarding(target)
    run = flow.start(text)
    assert len(run["suggestion"]) < 4
    assert flow.confirm(run["id"], {"customer_id": "a1", "name": "b2", "email": "c3", "plan": "d4"})["created"] == 1


def test_waiting_import_survives_a_restart(target, tmp_path):
    runs = str(tmp_path / "runs.db")
    run = Onboarding(target, runs).start(SAMPLE)
    assert Onboarding(target, runs).confirm(run["id"], MAPPING)["created"] == 3


def test_a_dropped_connection_is_retried():
    real, calls = TestClient(create_target()), []

    def flaky(request):
        calls.append(request.url.path)
        if len(calls) == 2:
            raise httpx.ConnectError("dropped")
        reply = real.put(request.url.path, content=request.content, headers={"content-type": "application/json"})
        return httpx.Response(reply.status_code, json=reply.json())

    flow = Onboarding(httpx.Client(transport=httpx.MockTransport(flaky), base_url="http://target"))
    assert flow.confirm(flow.start(SAMPLE)["id"], MAPPING)["status"] == "done"
    assert len(real.get("/customers").json()) == 3


@pytest.mark.parametrize("text", ["", "id,name\n", "id,id\n1,2\n"])
def test_unusable_files_are_refused(text):
    with pytest.raises(ValueError):
        read_csv(text)


def test_api(target, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from onboardflow import api

    monkeypatch.setattr(api, "onboarding", Onboarding(target))
    client = TestClient(api.app)
    run = client.post("/imports", content=SAMPLE).json()
    assert client.post(f"/imports/{run['id']}/mapping", json=MAPPING).json()["created"] == 3
    assert client.post(f"/imports/{run['id']}/mapping", json=MAPPING).status_code == 409
    assert client.post("/imports", content=b"\xff\xfe").status_code == 422
