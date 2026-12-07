from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from typing import Annotated, Any

import typer

from proxyrack.cli._context import get_profile_name
from proxyrack.cli._options import JsonOption
from proxyrack.cli.output import console, print_json, print_table
from proxyrack.config import load_settings, resolve_credentials, resolve_profile
from proxyrack.errors import ApiError, ProxyrackError
from proxyrack.networks import Network, sorted_networks
from proxyrack.proxy_control import ProxyControlClient

app = typer.Typer(
    help="Show the built-in proxy network registry with live availability",
    no_args_is_help=True,
)

PROBE_TIMEOUT = 5.0


def _probe_network(network: Network, username: str, api_key: str) -> bool | None:
    """True = subscription covers the network, False = rejected (407), None = unknown."""
    try:
        with ProxyControlClient(
            username, api_key, network.host, network.port, timeout=PROBE_TIMEOUT
        ) as client:
            client.concurrent()
    except ApiError as error:
        return False if error.status_code == 407 else None
    except Exception:  # noqa: BLE001 - any probe failure means "unknown"
        return None
    return True


def _format_availability(value: bool | None) -> str:
    if value is True:
        return "yes"
    if value is False:
        return "no"
    return "err"


@app.command("list")
def list_cmd(
    json_output: JsonOption = False,
    wide: Annotated[
        bool,
        typer.Option("--wide", help="Show the host column"),
    ] = False,
) -> None:
    """List the built-in proxy networks and their live availability."""
    settings = load_settings()
    try:
        profile = resolve_profile(get_profile_name(), settings)
    except ProxyrackError:
        profile = None
    default_network = profile.default_network if profile else None
    rows = sorted_networks()

    username = api_key = None
    with suppress(ProxyrackError):
        username, api_key = resolve_credentials(profile)
    availability: dict[str, bool | None] = {}
    if username is not None and api_key is not None:
        with ThreadPoolExecutor(max_workers=len(rows)) as pool:
            results = pool.map(lambda row: _probe_network(row, username, api_key), rows)
        availability = {row.key: result for row, result in zip(rows, results, strict=True)}

    if json_output:
        print_json(_rows_json(rows, default_network, availability))
        return
    columns: list[tuple[str, Any]] = [
        ("Key", lambda row: row.key),
        ("Label", lambda row: row.label),
    ]
    if wide:
        columns.insert(1, ("Category", lambda row: row.category))
        columns.insert(2, ("Host", lambda row: row.host))
    if username is not None and api_key is not None:
        columns.append(("Available", lambda row: _format_availability(availability[row.key])))
    columns.append(("Default", lambda row: row.key == default_network))
    print_table("Proxy networks", columns, rows, section_of=lambda row: row.category)
    if username is None or api_key is None:
        console.print(
            "[dim]availability not checked: no credentials found "
            "(set PROXYRACK_USERNAME/PROXYRACK_API_KEY or add a profile)[/dim]"
        )


def _rows_json(
    rows: list[Network], default_network: str | None, availability: dict[str, bool | None]
) -> list[dict[str, Any]]:
    return [
        {
            "key": row.key,
            "host": row.host,
            "port": row.port,
            "label": row.label,
            "category": row.category,
            "available": availability.get(row.key),
            "default": row.key == default_network,
        }
        for row in rows
    ]
