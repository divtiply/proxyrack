"""Shared Typer option annotations, client factories and reply parsing."""

from typing import Annotated, Any

import typer
from pydantic import BaseModel, ValidationError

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


def _unexpected_reply() -> ProxyrackError:
    return ProxyrackError("unexpected API reply; run with --json to see the raw response")


def parse_api_model(model: type[BaseModel], raw: object) -> Any:
    """Validate an API reply, or fail cleanly instead of a pydantic traceback."""
    try:
        return model.model_validate(raw)
    except ValidationError:
        raise _unexpected_reply() from None


def parse_api_list(model: type[BaseModel], raw: object) -> list[Any]:
    """Validate a list reply item by item, or fail cleanly instead of a traceback."""
    if not isinstance(raw, list):
        raise _unexpected_reply()
    return [parse_api_model(model, item) for item in raw]


def parse_api_shape(raw: object, shape: type) -> Any:
    """Require a list or dict reply shape, or fail cleanly instead of a traceback."""
    if not isinstance(raw, shape):
        raise _unexpected_reply()
    return raw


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
