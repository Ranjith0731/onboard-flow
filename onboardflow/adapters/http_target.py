"""Talks to the target system's REST API."""

import time

import httpx

from ..errors import UpstreamError


class HttpTarget:
    def __init__(self, client: httpx.Client, attempts: int = 3, wait_seconds: float = 0.2):
        self._client = client
        self._attempts = attempts
        self._wait = wait_seconds

    def upsert(self, customer_id: str, record: dict) -> bool:
        # Sending a record again is safe, because the target updates by customer ID.
        for attempt in range(1, self._attempts + 1):
            try:
                response = self._client.put(f"/customers/{customer_id}", json=record)
                response.raise_for_status()
                return response.json()["created"]
            except httpx.TransportError as error:  # a dropped connection is worth another try
                if attempt == self._attempts:
                    raise UpstreamError("The target system cannot be reached") from error
                time.sleep(self._wait * 2 ** (attempt - 1))
            except httpx.HTTPStatusError as error:  # a refusal will not change on retry
                raise UpstreamError(f"The target system refused customer {customer_id}") from error
        raise AssertionError("unreachable")
