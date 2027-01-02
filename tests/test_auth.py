import pytest

from onboardflow.adapters.accounts import SqliteAccounts
from onboardflow.adapters.database import Database
from onboardflow.application.auth import Auth, BadCredentials, TooManyAttempts


def make(clock):
    auth = Auth(SqliteAccounts(Database()), session_seconds=100, max_failures=3, lock_seconds=60, clock=clock)
    auth.register("Asha@Example.com", "correct-horse", "customer")
    return auth


def test_sign_in_and_out():
    auth = make(lambda: 0.0)
    token, user = auth.login("asha@example.com", "correct-horse")
    assert (user.email, user.role) == ("asha@example.com", "customer") and auth.user_for(token) == user
    auth.logout(token)
    assert auth.user_for(token) is None


def test_a_session_expires():
    now = [0.0]
    auth = make(lambda: now[0])
    token, _ = auth.login("asha@example.com", "correct-horse")
    now[0] = 101.0
    assert auth.user_for(token) is None


@pytest.mark.parametrize("email, password", [("asha@example.com", "wrong"), ("nobody@example.com", "correct-horse")])
def test_wrong_details_get_the_same_answer(email, password):
    with pytest.raises(BadCredentials, match="Wrong email or password"):
        make(lambda: 0.0).login(email, password)


def test_guessing_is_slowed_down():
    now = [0.0]
    auth = make(lambda: now[0])
    for _ in range(3):
        with pytest.raises(BadCredentials):
            auth.login("asha@example.com", "guess")
    with pytest.raises(TooManyAttempts):
        auth.login("asha@example.com", "correct-horse")
    now[0] = 61.0
    assert auth.login("asha@example.com", "correct-horse")


def test_short_passwords_are_refused():
    with pytest.raises(ValueError):
        make(lambda: 0.0).register("new@example.com", "short", "customer")
