"""Users, sessions, reset codes and failed sign-ins in SQLite."""

from ..domain.users import User
from .database import Database


class SqliteAccounts:
    def __init__(self, db: Database):
        self._db = db
        db.execute("CREATE TABLE IF NOT EXISTS users (email TEXT PRIMARY KEY, role TEXT NOT NULL, "
                   "password_hash TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, email TEXT NOT NULL, "
                   "expires_at REAL NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS failed_logins (email TEXT NOT NULL, at REAL NOT NULL)")

        db.execute("CREATE TABLE IF NOT EXISTS reset_codes (email TEXT PRIMARY KEY, code_hash TEXT NOT NULL, "
                   "expires_at REAL NOT NULL)")

    def set_password(self, email: str, password_hash: str) -> None:
        self._db.execute("UPDATE users SET password_hash = ? WHERE email = ?", (password_hash, email))

    def delete_sessions(self, email: str) -> None:
        self._db.execute("DELETE FROM sessions WHERE email = ?", (email,))

    def save_reset_code(self, email: str, code_hash: str, expires_at: float) -> None:
        self._db.execute("INSERT OR REPLACE INTO reset_codes VALUES (?, ?, ?)", (email, code_hash, expires_at))

    def use_reset_code(self, email: str, code_hash: str, now: float) -> bool:
        # One statement, so two requests cannot both use the same code.
        return self._db.execute("DELETE FROM reset_codes WHERE email = ? AND code_hash = ? AND expires_at > ?",
                                (email, code_hash, now)) == 1

    def delete_reset_code(self, email: str) -> None:
        self._db.execute("DELETE FROM reset_codes WHERE email = ?", (email,))

    def save_user(self, user: User, password_hash: str) -> None:
        self._db.execute("INSERT OR REPLACE INTO users VALUES (?, ?, ?)", (user.email, user.role, password_hash))

    def find_user(self, email: str) -> tuple[User, str] | None:
        rows = self._db.query("SELECT email, role, password_hash FROM users WHERE email = ?", (email,))
        return (User(rows[0][0], rows[0][1]), rows[0][2]) if rows else None

    def save_session(self, token_hash: str, email: str, expires_at: float) -> None:
        self._db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (token_hash, email, expires_at))

    def session_user(self, token_hash: str, now: float) -> User | None:
        rows = self._db.query("SELECT u.email, u.role FROM sessions s JOIN users u ON u.email = s.email "
                              "WHERE s.token_hash = ? AND s.expires_at > ?", (token_hash, now))
        return User(*rows[0]) if rows else None

    def delete_session(self, token_hash: str) -> None:
        self._db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))

    def add_failure(self, email: str, at: float) -> None:
        self._db.execute("INSERT INTO failed_logins VALUES (?, ?)", (email, at))

    def failures_since(self, email: str, since: float) -> int:
        return self._db.query("SELECT COUNT(*) FROM failed_logins WHERE email = ? AND at > ?", (email, since))[0][0]

    def clear_failures(self, email: str) -> None:
        self._db.execute("DELETE FROM failed_logins WHERE email = ?", (email,))
