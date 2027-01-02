"""Sign in and out, change or reset a password, and find out who a request belongs to."""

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


class PasswordRejected(ValueError):
    """A password change or reset was refused. The message says why."""


class Auth:
    def __init__(self, store: AccountStore, session_seconds: float = 8 * 3600, max_failures: int = 5,
                 lock_seconds: float = 900, reset_seconds: float = 1800, clock=time.time):
        self._store = store
        self._session_seconds = session_seconds
        self._max_failures = max_failures
        self._lock_seconds = lock_seconds
        self._reset_seconds = reset_seconds
        self._clock = clock

    def register(self, email: str, password: str, role: str) -> None:
        _check_length(password)
        self._store.save_user(User(email.strip().lower(), role), hash_password(password))

    def register_if_missing(self, email: str, password: str, role: str) -> None:
        """For demo accounts: a restart must not undo a password someone has changed."""
        if not self._store.find_user(email.strip().lower()):
            self.register(email, password, role)

    def change_password(self, email: str, current: str, new: str) -> None:
        """Needs the current password. Every session of this user ends, including this one."""
        email, now = email.strip().lower(), self._clock()
        if self._store.failures_since(email, now - self._lock_seconds) >= self._max_failures:
            raise TooManyAttempts("Too many failed attempts. Try again later.")
        found = self._store.find_user(email)
        if not found or not password_matches(current, found[1]):
            self._store.add_failure(email, now)
            raise PasswordRejected("The current password is wrong")
        _check_length(new)
        if new == current:
            raise PasswordRejected("The new password must be different")
        self._replace_password(email, new)

    def issue_reset_code(self, email: str) -> str:
        """For an administrator to hand to a user. A new code replaces the old one."""
        email = email.strip().lower()
        if not self._store.find_user(email):
            raise ValueError(f"There is no account for {email}")
        code = secrets.token_urlsafe(16)
        self._store.save_reset_code(email, _digest(code), self._clock() + self._reset_seconds)
        return code

    def reset_password(self, email: str, code: str, new: str) -> None:
        """Works once. A locked account can still be reset, because the code cannot be guessed."""
        email = email.strip().lower()
        _check_length(new)  # checked first, so a short password does not use up the code
        if not self._store.use_reset_code(email, _digest(code.strip()), self._clock()):
            raise PasswordRejected("The reset code is wrong or has expired")
        self._replace_password(email, new)

    def _replace_password(self, email: str, password: str) -> None:
        self._store.set_password(email, hash_password(password))
        self._store.delete_sessions(email)
        self._store.delete_reset_code(email)
        self._store.clear_failures(email)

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


def _check_length(password: str) -> None:
    if len(password) < MIN_PASSWORD:
        raise PasswordRejected(f"A password needs at least {MIN_PASSWORD} characters")


def _digest(token: str) -> str:
    """Only hashes of tokens and reset codes are stored, so a copy of the database cannot be used to get in."""
    return hashlib.sha256(token.encode()).hexdigest()
