import typer

from proxyrack_cli.cli._options import (
    ApiKeyOption,
    JsonOption,
    NetworkOption,
    ProxyOption,
    UsernameOption,
    make_proxy_control_client,
)
from proxyrack_cli.cli.output import print_json, print_table
from proxyrack_cli.models import ActiveConnection

app = typer.Typer(help="Active connections (Proxy-Control API)", no_args_is_help=True)


@app.command("list")
def list_cmd(
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """List active proxy connections."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        raw = client.list_active_connections()
    if json_output:
        print_json(raw)
        return
    connections = [ActiveConnection.model_validate(item) for item in raw]
    print_table(
        "Active connections",
        [
            ("Created", lambda c: c.create_time),
            ("Source", lambda c: c.source_addr),
            ("Destination", lambda c: c.dest_addr),
        ],
        connections,
    )
