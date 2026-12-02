from collections.abc import Callable
from typing import Annotated, Any

import typer

from proxyrack.cli._options import (
    JsonOption,
    NetworkOption,
    make_proxy_control_client,
    parse_api_list,
    parse_api_shape,
)
from proxyrack.cli.output import console, print_json, print_table
from proxyrack.errors import ProxyrackError
from proxyrack.models import StickySession

app = typer.Typer(
    help="Inspect and release sticky sessions (Proxy-Control API)", no_args_is_help=True
)


def _format_params(params: dict) -> str | None:
    if not params:
        return None
    return " ".join(f"{key}={value}" for key, value in params.items())


def _session_label(session: StickySession) -> str | None:
    if session.id is None:
        return None
    # The API reports ids as "{port}-{name}", or the bare port for unnamed sessions.
    return session.id.removeprefix(f"{session.port}-")


def _table_columns(wide: bool) -> list[tuple[str, Callable[[Any], Any]]]:
    columns: list[tuple[str, Callable[[Any], Any]]] = [
        ("Session", lambda s: _session_label(s)),
        ("Port", lambda s: s.port),
        ("IP", lambda s: s.proxy.ip if s.proxy else None),
        ("Proxy ID", lambda s: s.proxy.id if s.proxy else None),
        ("Country", lambda s: s.country),
        ("City", lambda s: s.proxy.city if s.proxy else None),
        ("ISP", lambda s: s.proxy.isp if s.proxy else None),
        ("Online", lambda s: s.proxy.online if s.proxy else None),
        ("Expires", lambda s: s.expire_time),
        ("Params", lambda s: _format_params(s.request_params)),
    ]
    if not wide:
        narrow = {"Proxy ID", "City", "ISP", "Params"}
        columns = [column for column in columns if column[0] not in narrow]
    return columns


@app.command("list")
def list_cmd(
    network: NetworkOption = None,
    json_output: JsonOption = False,
    wide: Annotated[
        bool,
        typer.Option("--wide", help="Show all columns (proxy ID, city, ISP, params)"),
    ] = False,
) -> None:
    """List active sticky sessions."""
    with make_proxy_control_client(network) as client:
        raw = client.list_sessions()
    if json_output:
        print_json(raw)
        return
    sessions = parse_api_list(StickySession, raw)
    print_table("Active sticky sessions", _table_columns(wide), sessions)


@app.command("show")
def show_cmd(
    session: Annotated[str, typer.Argument(help="Port number or session name")],
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """Show one sticky session by port number or session name."""
    if session.isdigit():
        with make_proxy_control_client(network) as client:
            raw = client.session_info(session)
        if json_output:
            print_json(raw)
            return
        info = StickySession.model_validate(raw)
        print_table("Sticky session", _table_columns(wide=True), [info])
        return
    # The lookup endpoint only accepts port numbers; resolve names via the list.
    with make_proxy_control_client(network) as client:
        sessions = parse_api_shape(client.list_sessions(), list)
    matches = [
        item
        for item in sessions
        if isinstance(item, dict)
        and (item.get("id") == session or str(item.get("id")).endswith(f"-{session}"))
    ]
    if not matches:
        raise ProxyrackError(
            f"no session named {session!r}; named sessions are listed as <port>-<name> ids"
        )
    if len(matches) > 1:
        ids = ", ".join(str(item.get("id")) for item in matches)
        raise ProxyrackError(f"session name {session!r} is ambiguous: {ids}")
    raw = matches[0]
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
    session: Annotated[
        str | None,
        typer.Option(
            "--session",
            help="Named session on that port to release (requires --port)",
        ),
    ] = None,
    release_all: Annotated[bool, typer.Option("--all", help="Release all sticky sessions")] = False,
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """Release one sticky session by port, or all of them."""
    if session is not None and port is None:
        raise ProxyrackError("--session requires --port <N>")
    if (port is None) == (not release_all):
        raise ProxyrackError("specify exactly one of --port <N> or --all")
    with make_proxy_control_client(network, port=port, session=session) as client:
        raw = client.release_all() if release_all else client.release()
    if json_output:
        print_json(raw)
        return
    if release_all:
        console.print("[green]Released all sticky sessions.[/green]")
    elif session is not None:
        console.print(f"[green]Released sticky session {session} on port {port}.[/green]")
    else:
        console.print(f"[green]Released sticky session on port {port}.[/green]")
