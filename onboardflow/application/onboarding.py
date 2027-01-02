"""Starts imports, lists the ones that wait for a person, and loads them once confirmed."""

import uuid

from langgraph.types import Command

from ..domain.sheet import read_csv
from ..errors import NotWaiting
from ..ports import WorkQueue


class Onboarding:
    def __init__(self, graph, queue: WorkQueue):
        self._graph = graph
        self._queue = queue

    def start(self, text: str) -> dict:
        columns, rows = read_csv(text)
        run_id = uuid.uuid4().hex
        view = self._view(run_id, self._graph.invoke({"columns": columns, "rows": rows}, self._config(run_id)))
        self._queue.add(run_id, {"rows": len(rows), "columns": columns})
        return view

    def pending(self, limit: int = 50) -> list[dict]:
        return self._queue.pending(limit)

    def get(self, run_id: str) -> dict:
        """The current state of an unfinished import, so a page reload loses nothing."""
        state = self._graph.get_state(self._config(run_id))
        if not state.next:
            raise NotWaiting("No unfinished import has this ID")
        if state.next == ("load",):
            return {"id": run_id, "status": "retry"}
        return {"id": run_id, "status": "waiting", **state.tasks[0].interrupts[0].value}

    def confirm(self, run_id: str, mapping: dict[str, str]) -> dict:
        if not self._queue.claim(run_id):
            raise NotWaiting("Nothing is waiting for a mapping here")
        try:
            # If an earlier load failed, carry on from the load step with the mapping already confirmed.
            failed_load = self._graph.get_state(self._config(run_id)).next == ("load",)
            step: Command | None = None if failed_load else Command(resume=mapping)
            view = self._view(run_id, self._graph.invoke(step, self._config(run_id)))
        except Exception:
            self._queue.release(run_id)
            raise
        if view["status"] == "done":
            self._queue.finish(run_id)
        else:
            self._queue.release(run_id)  # the mapping could not work, so it still needs a person
        return view

    @staticmethod
    def _config(run_id: str) -> dict:
        return {"configurable": {"thread_id": run_id}}

    @staticmethod
    def _view(run_id: str, state: dict) -> dict:
        if waiting := state.get("__interrupt__"):
            return {"id": run_id, "status": "waiting", **waiting[0].value}
        return {"id": run_id, "status": "done", **{k: state[k] for k in ("created", "updated", "rejected")}}
