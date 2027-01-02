"""Gives every request an ID and logs how long it took, so a problem can be traced."""

import logging
import time
import uuid

from fastapi import FastAPI, Request

log = logging.getLogger("requests")


def add_request_logging(app: FastAPI) -> None:
    @app.middleware("http")
    async def trace(request: Request, call_next):
        request_id = uuid.uuid4().hex[:12]
        started = time.perf_counter()
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        log.info("%s %s %s -> %s in %.0f ms", request_id, request.method, request.url.path,
                 response.status_code, (time.perf_counter() - started) * 1000)
        return response
