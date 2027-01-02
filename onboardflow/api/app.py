"""The HTTP layer. It only translates between web requests and the application."""

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from ..application.auth import Auth
from ..application.onboarding import Onboarding
from ..domain.fields import FIELDS
from ..errors import NotWaiting, UpstreamError
from .middleware import add_request_logging
from .security import add_auth

MAX_BYTES = 5_000_000


def create_app(onboarding: Onboarding, auth: Auth) -> FastAPI:
    app = FastAPI(title="OnboardFlow")
    add_request_logging(app)
    operator = [Depends(add_auth(app, auth)("operator"))]

    @app.exception_handler(NotWaiting)
    def not_waiting(_, error):
        return JSONResponse({"detail": str(error)}, status_code=409)

    @app.exception_handler(UpstreamError)
    def upstream(_, error):
        return JSONResponse({"detail": str(error)}, status_code=502)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/fields", dependencies=operator)
    def fields() -> list[dict]:
        return [{"name": name, "required": field.required} for name, field in FIELDS.items()]

    @app.post("/imports", dependencies=operator)
    async def start(request: Request) -> dict:
        """Send the CSV file as the request body."""
        body = await request.body()
        if len(body) > MAX_BYTES:
            raise HTTPException(413, "The file is larger than 5 MB")
        try:
            # The work is blocking, so it runs on a thread and does not freeze other requests.
            return await run_in_threadpool(onboarding.start, body.decode("utf-8"))
        except ValueError as error:  # also covers a file that is not UTF-8
            raise HTTPException(422, str(error)) from error

    @app.get("/imports", dependencies=operator)
    def pending(limit: int = Query(50, ge=1, le=200)) -> list[dict]:
        return onboarding.pending(limit)

    @app.get("/imports/{run_id}", dependencies=operator)
    def get(run_id: str) -> dict:
        return onboarding.get(run_id)

    @app.post("/imports/{run_id}/mapping", dependencies=operator)
    def confirm(run_id: str, mapping: dict[str, str]) -> dict:
        return onboarding.confirm(run_id, mapping)

    return app
