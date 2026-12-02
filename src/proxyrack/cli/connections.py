import typer

from proxyrack.cli._options import (
    JsonOption,
    NetworkOption,
    make_proxy_control_client,
)
from proxyrack.cli.output import print_json, print_table

app = typer.Typer(help="Active connections (Proxy-Control API)", no_args_is_help=True)


@app.command("list")
def list_cmd(
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """List active proxy connections."""
    with make_proxy_control_client(network) as client:
        connections = client.list_active_connections()
    if json_output:
        print_json(connections)
        return
    print_table(
        "Active connections",
        [
            ("Created", lambda c: c.create_time),
            ("Source", lambda c: c.source_addr),
            ("Destination", lambda c: c.dest_addr),
        ],
        connections,
    )
