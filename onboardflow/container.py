"""The one place where real classes are chosen and connected."""

import sqlite3

import httpx
from langgraph.checkpoint.sqlite import SqliteSaver

from .adapters.database import Database
from .adapters.http_target import HttpTarget
from .adapters.work_queue import SqliteWorkQueue
from .application.graph import build_graph
from .application.onboarding import Onboarding
from .config import Settings
from .ports import TargetSystem


def build_onboarding(settings: Settings | None = None, target: TargetSystem | None = None) -> Onboarding:
    settings = settings or Settings()
    target = target or HttpTarget(httpx.Client(base_url=settings.target_url))
    saver = SqliteSaver(sqlite3.connect(settings.runs_db, check_same_thread=False))
    return Onboarding(build_graph(target, saver), SqliteWorkQueue(Database(settings.runs_db)))
