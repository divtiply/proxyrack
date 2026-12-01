from typing import Annotated

import typer

from proxyrack_cli.cli._options import (
    ApiKeyOption,
    JsonOption,
    NetworkOption,
    ProxyOption,
    UsernameOption,
    make_proxy_control_client,
)
from proxyrack_cli.cli.output import console, print_json, print_table
from proxyrack_cli.errors import ProxyrackError
from proxyrack_cli.models import TemporaryPassword, TemporaryPasswordCreated

app = typer.Typer(help="Temporary passwords (Proxy-Control API)", no_args_is_help=True)


@app.command("list")
def list_cmd(
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """List temporary passwords."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        raw = client.list_temp_passwords()
    if json_output:
        print_json(raw)
        return
    passwords = [TemporaryPassword.model_validate(item) for item in raw]
    print_table(
        "Temporary passwords",
        [
            ("ID", lambda p: p.id),
            ("Label", lambda p: p.label),
            ("Expires", lambda p: p.expiration.time if p.expiration else None),
            ("Seconds left", lambda p: p.expiration.seconds if p.expiration else None),
        ],
        passwords,
    )


@app.command("create")
def create_cmd(
    label: Annotated[str, typer.Option("--label", help="Reference label for the password")],
    ttl: Annotated[
        int | None,
        typer.Option("--ttl", help="Validity in seconds"),
    ] = None,
    at: Annotated[
        int | None,
        typer.Option("--at", help="Expiry as a UNIX timestamp"),
    ] = None,
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Create a temporary password."""
    if (ttl is None) == (at is None):
        raise ProxyrackError("specify exactly one of --ttl <seconds> or --at <unix-timestamp>")
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        raw = client.create_temp_password(label, ttl_seconds=ttl, expire_at=at)
    created = TemporaryPasswordCreated.model_validate(raw)
    if json_output:
        print_json(raw)
        return
    console.print(f"label:    {created.label}")
    console.print(f"password: [bold]{created.password}[/bold]")
    if created.expiration:
        console.print(f"expires:  {created.expiration.time}")
