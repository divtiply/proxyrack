from collections.abc import Callable
from typing import Annotated, Any

import typer

from proxyrack.cli._context import is_verbose
from proxyrack.cli._options import (
    ApiKeyOption,
    JsonOption,
    NetworkOption,
    ProxyOption,
    UsernameOption,
    current_profile,
    make_proxy_control_client,
)
from proxyrack.cli.output import console, print_json, print_table
from proxyrack.config import load_settings, resolve_credentials, resolve_network
from proxyrack.errors import ProxyrackError
from proxyrack.models import StickySession
from proxyrack.proxy_control import ProxyControlClient

app = typer.Typer(
    help="Inspect and release sticky sessions (Proxy-Control API)", no_args_is_help=True
)


def _format_params(params: dict) -> str | None:
    if not params:
        return None
    return " ".join(f"{key}={value}" for key, value in params.items())


@app.command("list")
def list_cmd(
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
    wide: Annotated[
        bool,
        typer.Option("--wide", help="Show all columns (params, proxy ID, city, ISP)"),
    ] = False,
) -> None:
    """List active sticky sessions."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        raw = client.list_sessions()
    if json_output:
        print_json(raw)
        return
    sessions = [StickySession.model_validate(item) for item in raw]
    columns: list[tuple[str, Callable[[Any], Any]]] = [
        ("Session", lambda s: s.id),
        ("Port", lambda s: s.port),
        ("Expires", lambda s: s.expire_time),
        ("Params", lambda s: _format_params(s.request_params)),
        ("Proxy ID", lambda s: s.proxy.id if s.proxy else None),
        ("Country", lambda s: s.country),
        ("City", lambda s: s.proxy.city if s.proxy else None),
        ("ISP", lambda s: s.proxy.isp if s.proxy else None),
        ("IP", lambda s: s.proxy.ip if s.proxy else None),
        ("Online", lambda s: s.proxy.online if s.proxy else None),
    ]
    if not wide:
        narrow = {"Session", "Params", "Proxy ID", "City", "ISP"}
        columns = [column for column in columns if column[0] not in narrow]
    print_table("Active sticky sessions", columns, sessions)


@app.command("release")
def release_cmd(
    port: Annotated[
        int | None,
        typer.Option(
            "--port",
            help="Sticky port to release (the request is sent through that port)",
        ),
    ] = None,
    release_all: Annotated[bool, typer.Option("--all", help="Release all sticky sessions")] = False,
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Release one sticky session by port, or all of them."""
    if (port is None) == (not release_all):
        raise ProxyrackError("specify exactly one of --port <N> or --all")
    settings = load_settings()
    profile = current_profile(settings)
    host, base_port = resolve_network(network, proxy, settings, profile)
    resolved_username, resolved_api_key = resolve_credentials(username, api_key, settings, profile)
    with ProxyControlClient(
        resolved_username,
        resolved_api_key,
        host,
        port if port is not None else base_port,
        timeout=settings.timeout,
        verbose=is_verbose(),
    ) as client:
        raw = client.release_all() if release_all else client.release()
    if json_output:
        print_json(raw)
        return
    if release_all:
        console.print("[green]Released all sticky sessions.[/green]")
    else:
        console.print(f"[green]Released sticky session on port {port}.[/green]")
