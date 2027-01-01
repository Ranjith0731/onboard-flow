import os

import httpx
from fastapi import FastAPI, HTTPException, Request

from .service import Onboarding

MAX_BYTES = 5_000_000
app = FastAPI(title="OnboardFlow")
onboarding = Onboarding(httpx.Client(base_url=os.getenv("ONBOARDFLOW_TARGET_URL", "http://localhost:8001")),
                        os.getenv("ONBOARDFLOW_RUNS_DB", "runs.db"))


@app.post("/imports")
async def start(request: Request) -> dict:
    """Send the CSV file as the request body."""
    body = await request.body()
    if len(body) > MAX_BYTES:
        raise HTTPException(413, "The file is larger than 5 MB")
    try:
        return onboarding.start(body.decode("utf-8"))
    except ValueError as error:  # also covers a file that is not UTF-8
        raise HTTPException(422, str(error)) from error


@app.post("/imports/{run_id}/mapping")
def confirm(run_id: str, mapping: dict[str, str]) -> dict:
    try:
        return onboarding.confirm(run_id, mapping)
    except LookupError as error:
        raise HTTPException(409, str(error)) from error
    except httpx.HTTPError as error:
        raise HTTPException(502, "The target system did not accept the data") from error
