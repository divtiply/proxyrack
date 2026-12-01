"""Shared Typer option annotations and client factories."""

from typing import Annotated

import typer

from proxyrack_cli.account import AccountClient
from proxyrack_cli.cli._context import get_profile_name, is_verbose
from proxyrack_cli.config import (
    Profile,
    Settings,
    load_settings,
    resolve_credentials,
    resolve_network,
    resolve_profile,
)
from proxyrack_cli.proxy_control import ProxyControlClient

NetworkOption = Annotated[
    str | None,
    typer.Option("--network", help="Proxy network key (see `proxyrack networks list`)"),
]
ProxyOption = Annotated[
    str | None,
    typer.Option("--proxy", help="Proxy endpoint override, host:port"),
]
UsernameOption = Annotated[
    str | None, typer.Option("--username", help="Proxyrack account username")
]
ApiKeyOption = Annotated[
    str | None,
    typer.Option("--api-key", help="Proxyrack API key (used as the proxy password)"),
]
JsonOption = Annotated[bool, typer.Option("--json", help="Output raw API JSON")]


def current_profile(settings: Settings) -> Profile | None:
    return resolve_profile(get_profile_name(), settings)


def make_proxy_control_client(
    network: str | None,
    proxy: str | None,
    username: str | None,
    api_key: str | None,
) -> ProxyControlClient:
    settings = load_settings()
    profile = current_profile(settings)
    host, port = resolve_network(network, proxy, settings, profile)
    resolved_username, resolved_api_key = resolve_credentials(username, api_key, settings, profile)
    return ProxyControlClient(
        resolved_username,
        resolved_api_key,
        host,
        port,
        timeout=settings.timeout,
        verbose=is_verbose(),
    )


def make_account_client(username: str | None, api_key: str | None) -> AccountClient:
    settings = load_settings()
    profile = current_profile(settings)
    resolved_username, resolved_api_key = resolve_credentials(username, api_key, settings, profile)
    return AccountClient(
        resolved_username,
        resolved_api_key,
        timeout=settings.timeout,
        verbose=is_verbose(),
    )
