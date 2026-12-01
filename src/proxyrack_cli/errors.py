class ProxyrackError(Exception):
    """Base error for the Proxyrack wrapper and CLI."""


class ApiError(ProxyrackError):
    """Non-2xx API response."""

    def __init__(self, status_code: int, detail: str, retry_after: str | None = None):
        self.status_code = status_code
        self.detail = detail
        self.retry_after = retry_after
        message = f"HTTP {status_code}: {detail}"
        if status_code == 429 and retry_after:
            message += f" (retry after {retry_after}s)"
        super().__init__(message)
