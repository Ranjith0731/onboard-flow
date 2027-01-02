"""Errors the application raises. The API layer turns them into HTTP responses."""


class NotWaiting(LookupError):
    """There is nothing waiting for a person under this ID."""


class UpstreamError(RuntimeError):
    """The target system did not accept the data."""
