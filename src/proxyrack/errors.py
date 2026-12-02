class ProxyrackError(Exception):
    """Base error for the Proxyrack wrapper and CLI."""

    def __init__(self, message: str, *, raw: object | None = None):
        super().__init__(message)
        self.raw = raw


# Proxyrack-specific API response codes (help.proxyrack.com, "API Response Codes")
_CODE_HINTS = {
    407: (
        "authentication failed; use the API key as the proxy password "
        "and connect from an allowed IP"
    ),
    460: "geo-targeting is not enabled for this network",
    461: "sticky port limit reached for the subscription",
    463: "malformed request",
    464: "host not allowed",
    465: "port not allowed",
    466: "thread limit exceeded; reduce concurrent connections",
    467: (
        "hourly release limit exceeded; it resets within the hour "
        "(geo parameter changes count as releases)"
    ),
    560: "geo location not found",
    561: "proxy unreachable",
    562: "proxy not found",
    563: "service unavailable",
    564: "proxy not online",
    565: "proxy handshake failed",
}
_RETRY_LIMIT_CODES = (429, 466, 467)


class ApiError(ProxyrackError):
    """Non-2xx API response."""

    def __init__(self, status_code: int, detail: str, retry_after: str | None = None):
        self.status_code = status_code
        self.detail = detail
        self.retry_after = retry_after
        message = f"HTTP {status_code}: {detail}"
        hint = _CODE_HINTS.get(status_code)
        if hint:
            message += f" — {hint}"
        if status_code in _RETRY_LIMIT_CODES and retry_after:
            message += f" (retry after {retry_after}s)"
        super().__init__(message)
