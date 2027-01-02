"""The interfaces the application depends on. Adapters implement them."""

from typing import Protocol


class TargetSystem(Protocol):
    """The system the customer is moving into."""

    def upsert(self, customer_id: str, record: dict) -> bool:
        """Create or update one customer. Returns True when it was new."""
        ...


class WorkQueue(Protocol):
    """Items that wait for a person."""

    def add(self, item_id: str, summary: dict) -> None: ...

    def pending(self, limit: int) -> list[dict]: ...

    def claim(self, item_id: str) -> bool:
        """Reserve an item for one decision. False if it is not waiting or someone else has it."""
        ...

    def finish(self, item_id: str) -> None: ...

    def release(self, item_id: str) -> None: ...
