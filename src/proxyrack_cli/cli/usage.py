import typer

from proxyrack_cli.cli._options import (
    ApiKeyOption,
    JsonOption,
    NetworkOption,
    ProxyOption,
    UsernameOption,
    make_proxy_control_client,
)
from proxyrack_cli.cli.output import console, print_json, print_raw, print_table
from proxyrack_cli.models import AccountStats

app = typer.Typer(help="Usage stats (Proxy-Control API)", no_args_is_help=True)


@app.command("concurrent")
def concurrent_cmd(
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Show the current concurrent-usage count."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        value = client.concurrent()
    if json_output:
        print_json(value)
        return
    print_raw(value)


@app.command("stats")
def stats_cmd(
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Show account usage stats."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        raw = client.stats()
    if json_output:
        print_json(raw)
        return
    stats = AccountStats.model_validate(raw)
    if stats.release is None:
        print_raw("no recognizable stats in response; try --json for the full payload")
        return
    release = stats.release
    print_table(
        "Account stats",
        [
            ("Releases used", lambda _: release.count),
            ("Releases limit (per hour)", lambda _: release.limit),
        ],
        [stats],
    )
    console.print("[dim]full payload: add --json[/dim]")
