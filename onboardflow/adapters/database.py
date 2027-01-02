"""A small thread-safe wrapper around SQLite. Web requests run on several threads."""

import sqlite3
import threading
import weakref


class Database:
    def __init__(self, path: str = ":memory:"):
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._lock = threading.Lock()
        weakref.finalize(self, self._db.close)  # close the file when no longer used

    def query(self, sql: str, args: tuple = ()) -> list[tuple]:
        with self._lock:
            return self._db.execute(sql, args).fetchall()

    def execute(self, sql: str, args: tuple = ()) -> int:
        """Run a change and return how many rows it touched."""
        with self._lock:
            return self._db.execute(sql, args).rowcount
