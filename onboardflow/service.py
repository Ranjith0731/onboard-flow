import csv
import io
import sqlite3
import uuid

import httpx
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from .graph import build_graph


def read_csv(text: str) -> tuple[list[str], list[dict]]:
    reader = csv.DictReader(io.StringIO(text.removeprefix("\ufeff")), restval="")
    columns = list(reader.fieldnames or [])
    if not columns or len(set(columns)) != len(columns):
        raise ValueError("The file needs a header row with a different name for each column")
    rows = [{c: row[c] for c in columns} for row in reader]
    if not rows:
        raise ValueError("The file has no rows")
    return columns, rows


class Onboarding:
    def __init__(self, target: httpx.Client, runs_db: str = ":memory:"):
        self.graph = build_graph(target, SqliteSaver(sqlite3.connect(runs_db, check_same_thread=False)))

    def start(self, text: str) -> dict:
        columns, rows = read_csv(text)
        run_id = uuid.uuid4().hex
        return self._view(run_id, self.graph.invoke({"columns": columns, "rows": rows}, self._config(run_id)))

    def confirm(self, run_id: str, mapping: dict[str, str]) -> dict:
        if self.graph.get_state(self._config(run_id)).next != ("review",):
            raise LookupError("Nothing is waiting for a mapping here")
        return self._view(run_id, self.graph.invoke(Command(resume=mapping), self._config(run_id)))

    @staticmethod
    def _config(run_id: str) -> dict:
        return {"configurable": {"thread_id": run_id}}

    @staticmethod
    def _view(run_id: str, state: dict) -> dict:
        if waiting := state.get("__interrupt__"):
            return {"id": run_id, "status": "waiting", **waiting[0].value}
        return {"id": run_id, "status": "done", **{k: state[k] for k in ("created", "updated", "rejected")}}
