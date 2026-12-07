"""Shared Typer option annotations and client factories."""

from typing import Annotated

import typer

from proxyrack.account import AccountClient
from proxyrack.cli._context import get_profile_name, is_verbose
from proxyrack.config import (
    Profile,
    Settings,
    load_settings,
    resolve_credentials,
    resolve_network,
    resolve_profile,
)
from proxyrack.errors import ProxyrackError
from proxyrack.proxy_control import ProxyControlClient

NetworkOption = Annotated[
    str | None,
    typer.Option("--network", help="Proxy network key (see `proxyrack networks list`)"),
]
JsonOption = Annotated[bool, typer.Option("--json", help="Output raw API JSON")]


def ensure_session_has_port(port: int | None, session: str | None) -> None:
    """A named session only exists on a sticky port; routing commands need both."""
    if session is not None and port is None:
        raise ProxyrackError("--session requires --port <N>")


def current_profile(settings: Settings) -> Profile | None:
    return resolve_profile(get_profile_name(), settings)


def make_proxy_control_client(
    network: str | None, port: int | None = None, session: str | None = None
) -> ProxyControlClient:
    settings = load_settings()
    profile = current_profile(settings)
    host, base_port = resolve_network(network, profile)
    resolved_username, resolved_api_key = resolve_credentials(profile)
    username = resolved_username
    if session is not None:
        username = f"{username};session={session}"
    return ProxyControlClient(
        username,
        resolved_api_key,
        host,
        port if port is not None else base_port,
        timeout=settings.timeout,
        verbose=is_verbose(),
    )


def make_account_client() -> AccountClient:
    settings = load_settings()
    profile = current_profile(settings)
    resolved_username, resolved_api_key = resolve_credentials(profile)
    return AccountClient(
        resolved_username,
        resolved_api_key,
        timeout=settings.timeout,
        verbose=is_verbose(),
    )
