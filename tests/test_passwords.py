import sys

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from onboardflow import reset_password
from onboardflow.adapters.accounts import SqliteAccounts
from onboardflow.adapters.database import Database
from onboardflow.api.security import add_auth
from onboardflow.application.auth import Auth, BadCredentials, PasswordRejected, TooManyAttempts

EMAIL, OLD, NEW = "asha@example.com", "correct-horse", "battery-staple"


def make(clock=lambda: 0.0):
    auth = Auth(SqliteAccounts(Database()), max_failures=3, lock_seconds=60, reset_seconds=100, clock=clock)
    auth.register(EMAIL, OLD, "operator")
    return auth


def test_changing_a_password_ends_every_session():
    auth = make()
    first, _ = auth.login(EMAIL, OLD)
    second, _ = auth.login(EMAIL, OLD)
    auth.change_password(EMAIL, OLD, NEW)
    assert auth.user_for(first) is None and auth.user_for(second) is None
    assert auth.login(EMAIL, NEW)
    with pytest.raises(BadCredentials):
        auth.login(EMAIL, OLD)


@pytest.mark.parametrize("current, new", [("wrong", NEW), (OLD, "short"), (OLD, OLD)])
def test_a_bad_change_is_refused(current, new):
    auth = make()
    with pytest.raises(PasswordRejected):
        auth.change_password(EMAIL, current, new)
    assert auth.login(EMAIL, OLD)


def test_guessing_the_current_password_is_slowed_down():
    auth = make()
    for _ in range(3):
        with pytest.raises(PasswordRejected):
            auth.change_password(EMAIL, "guess", NEW)
    with pytest.raises(TooManyAttempts):
        auth.change_password(EMAIL, OLD, NEW)


def test_a_reset_code_works_once_even_when_locked_out():
    auth = make()
    token, _ = auth.login(EMAIL, OLD)
    for _ in range(3):
        with pytest.raises(BadCredentials):
            auth.login(EMAIL, "guess")
    code = auth.issue_reset_code(EMAIL)
    with pytest.raises(PasswordRejected):
        auth.reset_password(EMAIL, code, "short")
    auth.reset_password(EMAIL, code, NEW)
    assert auth.user_for(token) is None and auth.login(EMAIL, NEW)
    with pytest.raises(PasswordRejected):
        auth.reset_password(EMAIL, code, "another-password")


def test_old_and_replaced_codes_are_refused():
    now = [0.0]
    auth = make(lambda: now[0])
    replaced, latest = auth.issue_reset_code(EMAIL), auth.issue_reset_code(EMAIL)
    with pytest.raises(PasswordRejected):
        auth.reset_password(EMAIL, replaced, NEW)
    now[0] = 101.0
    with pytest.raises(PasswordRejected):
        auth.reset_password(EMAIL, latest, NEW)


def test_a_restart_keeps_a_changed_demo_password():
    auth = make()
    auth.change_password(EMAIL, OLD, NEW)
    auth.register_if_missing(EMAIL, OLD, "operator")
    assert auth.login(EMAIL, NEW)


def test_password_endpoints():
    auth = make()
    app = FastAPI()
    add_auth(app, auth)
    client = TestClient(app)
    change = {"current_password": OLD, "new_password": NEW}
    assert client.post("/auth/password", json=change).status_code == 401
    token, _ = auth.login(EMAIL, OLD)
    headers = {"authorization": f"Bearer {token}"}
    wrong = {"current_password": "wrong", "new_password": NEW}
    assert client.post("/auth/password", json=wrong, headers=headers).status_code == 400
    assert client.post("/auth/password", json=change, headers=headers).status_code == 200
    reset = {"email": EMAIL, "code": auth.issue_reset_code(EMAIL), "new_password": OLD}
    assert client.post("/auth/reset", json=reset).status_code == 200
    assert client.post("/auth/reset", json=reset).status_code == 400


def test_the_admin_command_prints_a_usable_code(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ONBOARDFLOW_RUNS_DB", str(tmp_path / "runs.db"))
    monkeypatch.setenv("ONBOARDFLOW_DEMO_USERS", "0")
    auth = Auth(SqliteAccounts(Database(str(tmp_path / "runs.db"))))
    auth.register(EMAIL, OLD, "operator")
    monkeypatch.setattr(sys, "argv", ["reset_password", EMAIL])
    reset_password.main()
    auth.reset_password(EMAIL, capsys.readouterr().out.split()[-1], NEW)
    assert auth.login(EMAIL, NEW)
    monkeypatch.setattr(sys, "argv", ["reset_password", "nobody@example.com"])
    with pytest.raises(SystemExit, match="no account"):
        reset_password.main()
