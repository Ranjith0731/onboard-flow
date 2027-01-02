"""The interfaces the application depends on. Adapters implement them."""

from typing import Protocol

from .domain.users import User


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


class AccountStore(Protocol):
    """Users, their sessions and failed sign-ins."""

    def save_user(self, user: User, password_hash: str) -> None: ...

    def find_user(self, email: str) -> tuple[User, str] | None: ...

    def save_session(self, token_hash: str, email: str, expires_at: float) -> None: ...

    def session_user(self, token_hash: str, now: float) -> User | None: ...

    def delete_session(self, token_hash: str) -> None: ...

    def add_failure(self, email: str, at: float) -> None: ...

    def failures_since(self, email: str, since: float) -> int: ...

    def clear_failures(self, email: str) -> None: ...
