import typer

from proxyrack_cli.cli._context import get_profile_name
from proxyrack_cli.cli._options import JsonOption
from proxyrack_cli.cli.output import print_json, print_table
from proxyrack_cli.config import load_settings, resolve_profile
from proxyrack_cli.errors import ProxyrackError
from proxyrack_cli.networks import NETWORKS

app = typer.Typer(help="Show the built-in proxy network registry", no_args_is_help=True)


@app.command("list")
def list_cmd(json_output: JsonOption = False) -> None:
    """List the built-in proxy networks."""
    settings = load_settings()
    try:
        profile = resolve_profile(get_profile_name(), settings)
    except ProxyrackError:
        profile = None
    default_network = profile.default_network if profile else None
    rows = [NETWORKS[key] for key in sorted(NETWORKS)]
    if json_output:
        print_json(
            [
                {
                    "key": row.key,
                    "host": row.host,
                    "port": row.port,
                    "label": row.label,
                    "default": row.key == default_network,
                }
                for row in rows
            ]
        )
        return
    print_table(
        "Proxy networks",
        [
            ("Key", lambda row: row.key),
            ("Host", lambda row: row.host),
            ("Port", lambda row: row.port),
            ("Label", lambda row: row.label),
            ("Default", lambda row: row.key == default_network),
        ],
        rows,
    )
