from typing import Annotated

import typer

from proxyrack_cli.cli._context import is_verbose
from proxyrack_cli.cli._options import (
    ApiKeyOption,
    JsonOption,
    NetworkOption,
    ProxyOption,
    UsernameOption,
    current_profile,
    make_proxy_control_client,
)
from proxyrack_cli.cli.output import console, print_json, print_table
from proxyrack_cli.config import load_settings, resolve_credentials, resolve_network
from proxyrack_cli.errors import ProxyrackError
from proxyrack_cli.models import StickySession
from proxyrack_cli.proxy_control import ProxyControlClient

app = typer.Typer(
    help="Inspect and release sticky sessions (Proxy-Control API)", no_args_is_help=True
)


@app.command("list")
def list_cmd(
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """List active sticky sessions."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        raw = client.list_sessions()
    if json_output:
        print_json(raw)
        return
    sessions = [StickySession.model_validate(item) for item in raw]
    print_table(
        "Active sticky sessions",
        [
            ("ID", lambda s: s.id),
            ("Port", lambda s: s.port),
            ("Expires", lambda s: s.expire_time),
            ("Auto-replace", lambda s: s.auto_replace),
            ("Country", lambda s: s.country),
            ("City", lambda s: s.proxy.city if s.proxy else None),
            ("IP", lambda s: s.proxy.ip if s.proxy else None),
            ("Online", lambda s: s.proxy.online if s.proxy else None),
        ],
        sessions,
    )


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
