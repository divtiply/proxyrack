from collections.abc import Callable
from typing import Annotated, Any

import typer

from proxyrack.cli._context import is_verbose
from proxyrack.cli._options import (
    JsonOption,
    NetworkOption,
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


def _table_columns(wide: bool) -> list[tuple[str, Callable[[Any], Any]]]:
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
    return columns


@app.command("list")
def list_cmd(
    network: NetworkOption = None,
    json_output: JsonOption = False,
    wide: Annotated[
        bool,
        typer.Option("--wide", help="Show all columns (params, proxy ID, city, ISP)"),
    ] = False,
) -> None:
    """List active sticky sessions."""
    with make_proxy_control_client(network) as client:
        raw = client.list_sessions()
    if json_output:
        print_json(raw)
        return
    sessions = [StickySession.model_validate(item) for item in raw]
    print_table("Active sticky sessions", _table_columns(wide), sessions)


@app.command("show")
def show_cmd(
    session: Annotated[str, typer.Argument(help="Port number or session name")],
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """Show one sticky session by port number or session name."""
    with make_proxy_control_client(network) as client:
        raw = client.session_info(session)
    if json_output:
        print_json(raw)
        return
    info = StickySession.model_validate(raw)
    print_table("Sticky session", _table_columns(wide=True), [info])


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
    json_output: JsonOption = False,
) -> None:
    """Release one sticky session by port, or all of them."""
    if (port is None) == (not release_all):
        raise ProxyrackError("specify exactly one of --port <N> or --all")
    settings = load_settings()
    profile = current_profile(settings)
    host, base_port = resolve_network(network, profile)
    resolved_username, resolved_api_key = resolve_credentials(profile)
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
