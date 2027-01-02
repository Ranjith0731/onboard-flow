"""All settings come from environment variables and are read in one place."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    runs_db: str = ":memory:"
    demo_users: bool = False
    target_url: str = "http://localhost:8001"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            runs_db=os.getenv("ONBOARDFLOW_RUNS_DB", "runs.db"),
            demo_users=os.getenv("ONBOARDFLOW_DEMO_USERS", "1") == "1",
            target_url=os.getenv("ONBOARDFLOW_TARGET_URL", cls.target_url),
        )
