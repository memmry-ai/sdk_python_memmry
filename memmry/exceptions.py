"""Exception hierarchy for the memmry SDK."""


class MemmryError(Exception):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class AuthError(MemmryError):
    """401 or missing API key."""


class NotFoundError(MemmryError):
    """404."""


class QuotaError(MemmryError):
    """429 rate limit/quota."""


class TimeoutError(MemmryError):
    """Request timed out."""


class RetryError(MemmryError):
    """All retries exhausted."""
