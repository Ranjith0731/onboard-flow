"""Suggest a mapping, wait for a person to check it, then clean the rows and load them."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from ..domain.mapping import check_mapping, convert, suggest
from ..ports import TargetSystem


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


def build_graph(target: TargetSystem, checkpointer):
    def load(state: State) -> State:
        created = 0
        for record in state["records"]:
            body = {k: v for k, v in record.items() if k != "customer_id"}
            created += target.upsert(record["customer_id"], body)
        return {"created": created, "updated": len(state["records"]) - created}

    graph = StateGraph(State)
    graph.add_node("propose", propose)
    graph.add_node("review", review)
    graph.add_node("clean", clean)
    graph.add_node("load", load)
    for start, end in ((START, "propose"), ("propose", "review"), ("review", "clean"), ("clean", "load"),
                       ("load", END)):
        graph.add_edge(start, end)
    return graph.compile(checkpointer=checkpointer)
