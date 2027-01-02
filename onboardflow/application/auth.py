"""Sign in, sign out, and find out who a request belongs to."""

import hashlib
import secrets
import time

from ..domain.users import MIN_PASSWORD, User, hash_password, password_matches
from ..ports import AccountStore

# Checked when the email is unknown, so both cases take the same time.
_NO_USER = hash_password("no such user")


class BadCredentials(Exception):
    pass


class TooManyAttempts(Exception):
    pass


class Auth:
    def __init__(self, store: AccountStore, session_seconds: float = 8 * 3600, max_failures: int = 5,
                 lock_seconds: float = 900, clock=time.time):
        self._store = store
        self._session_seconds = session_seconds
        self._max_failures = max_failures
        self._lock_seconds = lock_seconds
        self._clock = clock

    def register(self, email: str, password: str, role: str) -> None:
        if len(password) < MIN_PASSWORD:
            raise ValueError(f"A password needs at least {MIN_PASSWORD} characters")
        self._store.save_user(User(email.strip().lower(), role), hash_password(password))

    def login(self, email: str, password: str) -> tuple[str, User]:
        email, now = email.strip().lower(), self._clock()
        if self._store.failures_since(email, now - self._lock_seconds) >= self._max_failures:
            raise TooManyAttempts("Too many failed attempts. Try again later.")
        found = self._store.find_user(email)
        correct = password_matches(password, found[1] if found else _NO_USER)
        if not found or not correct:
            self._store.add_failure(email, now)
            raise BadCredentials("Wrong email or password")
        self._store.clear_failures(email)
        token = secrets.token_urlsafe(32)
        self._store.save_session(_digest(token), email, now + self._session_seconds)
        return token, found[0]

    def user_for(self, token: str) -> User | None:
        return self._store.session_user(_digest(token), self._clock())

    def logout(self, token: str) -> None:
        self._store.delete_session(_digest(token))


def _digest(token: str) -> str:
    """Only a hash of the token is stored, so a copy of the database cannot be used to sign in."""
    return hashlib.sha256(token.encode()).hexdigest()
