from typing import Annotated

import typer
from pydantic import ValidationError

from proxyrack.cli._options import (
    JsonOption,
    NetworkOption,
    make_proxy_control_client,
)
from proxyrack.cli.output import console, print_json, print_table
from proxyrack.errors import ProxyrackError
from proxyrack.models import WhitelistedIp

app = typer.Typer(help="Manage the dynamic IP whitelist (Proxy-Control API)", no_args_is_help=True)


@app.command("list")
def list_cmd(
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """List whitelisted IP addresses."""
    with make_proxy_control_client(network) as client:
        raw = client.list_ip_whitelist()
    if json_output:
        print_json(raw)
        return
    entries = [WhitelistedIp.model_validate(item) for item in raw]
    print_table(
        "Whitelisted IPs",
        [
            ("ID", lambda e: e.id),
            ("IP", lambda e: e.ip),
            ("Label", lambda e: e.label),
            ("Expires", lambda e: e.expiration.time if e.expiration else None),
            ("Seconds left", lambda e: e.expiration.seconds if e.expiration else None),
        ],
        entries,
    )


@app.command("add")
def add_cmd(
    expire_time: Annotated[
        str,
        typer.Option(
            "--expire-time",
            help=(
                "Expiration: seconds, UNIX timestamp, or ISO date "
                "(e.g. 86400, 1796164795, 2026-06-30T15:00:00Z)"
            ),
        ),
    ],
    ip: Annotated[
        str | None,
        typer.Option("--ip", help="IP to whitelist (default: your current IP)"),
    ] = None,
    label: Annotated[str | None, typer.Option("--label", help="Reference label")] = None,
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """Whitelist an IP address (default: your current IP)."""
    with make_proxy_control_client(network) as client:
        raw = client.add_ip_whitelist(ip=ip, label=label, expire_time=expire_time)
    if json_output:
        print_json(raw)
        return
    try:
        added = WhitelistedIp.model_validate(raw)
    except ValidationError:
        raise ProxyrackError(
            "unexpected API reply; run with --json to see the raw response"
        ) from None
    console.print(f"[green]Whitelisted {added.ip or ip}[/green] (id {added.id})")
    if added.expiration:
        console.print(f"expires: {added.expiration.time}")


@app.command("remove")
def remove_cmd(
    entry_id: Annotated[
        str,
        typer.Argument(help="Whitelist entry ID (see `proxyrack whitelist list`)"),
    ],
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """Remove a whitelisted IP by its ID."""
    with make_proxy_control_client(network) as client:
        raw = client.delete_ip_whitelist(entry_id)
    if json_output:
        print_json(raw)
        return
    console.print(f"[green]Removed whitelist entry {entry_id}.[/green]")
