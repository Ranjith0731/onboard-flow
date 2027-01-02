"""Entry point: uvicorn onboardflow.main:app"""

import logging

from .api.app import create_app
from .config import Settings
from .container import build_auth, build_onboarding

logging.basicConfig(level=logging.INFO)
settings = Settings.from_env()
app = create_app(build_onboarding(settings), build_auth(settings))
