"""Entry point: uvicorn onboardflow.main:app"""

import logging

from .api.app import create_app
from .config import Settings
from .container import build_onboarding

logging.basicConfig(level=logging.INFO)
app = create_app(build_onboarding(Settings.from_env()))
