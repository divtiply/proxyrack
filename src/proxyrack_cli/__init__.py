"""Proxyrack API wrapper and CLI client."""

from proxyrack_cli.account import AccountClient
from proxyrack_cli.errors import ApiError, ProxyrackError
from proxyrack_cli.proxy_control import ProxyControlClient

__version__ = "0.1.0"

__all__ = [
    "AccountClient",
    "ApiError",
    "ProxyControlClient",
    "ProxyrackError",
    "__version__",
]
