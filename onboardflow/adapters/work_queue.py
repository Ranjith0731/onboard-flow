"""The queue of items waiting for a person, kept in SQLite."""

import json
import time

from .database import Database


class SqliteWorkQueue:
    def __init__(self, db: Database, lease_seconds: float = 60, clock=time.time):
        self._db = db
        self._lease = lease_seconds
        self._clock = clock
        db.execute("CREATE TABLE IF NOT EXISTS work (id TEXT PRIMARY KEY, status TEXT NOT NULL, "
                   "summary TEXT NOT NULL, created_at REAL NOT NULL, claimed_at REAL)")
        db.execute("CREATE INDEX IF NOT EXISTS work_by_status ON work (status, created_at)")

    def add(self, item_id: str, summary: dict) -> None:
        self._db.execute("INSERT INTO work VALUES (?, 'waiting', ?, ?, NULL)",
                         (item_id, json.dumps(summary), self._clock()))

    def pending(self, limit: int) -> list[dict]:
        rows = self._db.query("SELECT id, summary FROM work WHERE status = 'waiting' ORDER BY created_at LIMIT ?",
                              (limit,))
        return [{"id": item_id, **json.loads(summary)} for item_id, summary in rows]

    def claim(self, item_id: str) -> bool:
        # One UPDATE with the condition inside it: only one caller can win.
        # A claim older than the lease is treated as abandoned, for example after a crash.
        now = self._clock()
        return self._db.execute(
            "UPDATE work SET status = 'deciding', claimed_at = ? "
            "WHERE id = ? AND (status = 'waiting' OR (status = 'deciding' AND claimed_at < ?))",
            (now, item_id, now - self._lease)) == 1

    def finish(self, item_id: str) -> None:
        self._db.execute("UPDATE work SET status = 'done' WHERE id = ?", (item_id,))

    def release(self, item_id: str) -> None:
        self._db.execute("UPDATE work SET status = 'waiting', claimed_at = NULL WHERE id = ?", (item_id,))
