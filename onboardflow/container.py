"""The one place where real classes are chosen and connected."""

import sqlite3
import weakref

import httpx
from langgraph.checkpoint.sqlite import SqliteSaver

from .adapters.accounts import SqliteAccounts
from .adapters.database import Database
from .adapters.http_target import HttpTarget
from .adapters.work_queue import SqliteWorkQueue
from .application.auth import Auth
from .application.graph import build_graph
from .application.onboarding import Onboarding
from .config import Settings
from .ports import TargetSystem

ROLES = ("operator",)
DEMO_PASSWORD = "demo-pass-123"  # for local demos only; set ONBOARDFLOW_DEMO_USERS=0 to turn them off
DEMO_USERS = (("operator@example.com", "operator"),)


def build_auth(settings: Settings) -> Auth:
    auth = Auth(SqliteAccounts(Database(settings.runs_db)))
    if settings.demo_users:
        for email, role in DEMO_USERS:
            auth.register_if_missing(email, DEMO_PASSWORD, role)
    return auth


def build_onboarding(settings: Settings | None = None, target: TargetSystem | None = None) -> Onboarding:
    settings = settings or Settings()
    target = target or HttpTarget(httpx.Client(base_url=settings.target_url))
    connection = sqlite3.connect(settings.runs_db, check_same_thread=False)
    saver = SqliteSaver(connection)
    weakref.finalize(saver, connection.close)
    return Onboarding(build_graph(target, saver), SqliteWorkQueue(Database(settings.runs_db)))
