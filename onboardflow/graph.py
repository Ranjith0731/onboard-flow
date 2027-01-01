"""Suggest a mapping, wait for a person to check it, then clean the rows and load them."""

from typing import TypedDict

import httpx
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy, interrupt

from .mapping import check_mapping, convert, suggest


class State(TypedDict, total=False):
    columns: list[str]
    rows: list[dict]
    suggestion: dict[str, dict]
    mapping: dict[str, str]
    records: list[dict]
    rejected: list[dict]
    created: int
    updated: int


def propose(state: State) -> State:
    return {"suggestion": suggest(state["columns"], state["rows"])}


def review(state: State) -> State:
    """Stops here until a person sends the final mapping. A bad mapping asks again with the reason."""
    problem = None
    while True:
        mapping = {field: s["column"] for field, s in state["suggestion"].items()}
        records, rejected = convert(state["rows"], mapping)
        answer = interrupt({
            "suggestion": state["suggestion"],
            "columns": state["columns"],
            "ready": len(records),
            "rejected": rejected,
            "problem": problem,
        })
        try:
            check_mapping(answer, state["columns"])
            return {"mapping": answer}
        except ValueError as error:
            problem = str(error)


def clean(state: State) -> State:
    records, rejected = convert(state["rows"], state["mapping"])
    return {"records": records, "rejected": rejected}


def build_graph(target: httpx.Client, checkpointer):
    def load(state: State) -> State:
        created = 0
        for record in state["records"]:
            body = {k: v for k, v in record.items() if k != "customer_id"}
            response = target.put(f"/customers/{record['customer_id']}", json=body)
            response.raise_for_status()
            created += response.json()["created"]
        return {"created": created, "updated": len(state["records"]) - created}

    graph = StateGraph(State)
    graph.add_node("propose", propose)
    graph.add_node("review", review)
    graph.add_node("clean", clean)
    # Loading again after a dropped connection is safe, because the target updates by customer ID.
    graph.add_node("load", load, retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.2,
                                                          retry_on=httpx.TransportError))
    for start, end in ((START, "propose"), ("propose", "review"), ("review", "clean"), ("clean", "load"),
                       ("load", END)):
        graph.add_edge(start, end)
    return graph.compile(checkpointer=checkpointer)
