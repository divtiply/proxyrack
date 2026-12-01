from typing import Annotated

import typer

from proxyrack_cli.cli import (
    config as config_commands,
)
from proxyrack_cli.cli import (
    connections as connections_commands,
)
from proxyrack_cli.cli import (
    networks as networks_commands,
)
from proxyrack_cli.cli import (
    passwords as passwords_commands,
)
from proxyrack_cli.cli import (
    profile as profile_commands,
)
from proxyrack_cli.cli import (
    proxy_url,
)
from proxyrack_cli.cli import (
    sessions as sessions_commands,
)
from proxyrack_cli.cli import (
    subusers as subusers_commands,
)
from proxyrack_cli.cli import (
    usage as usage_commands,
)
from proxyrack_cli.cli._context import set_profile_name, set_verbose
from proxyrack_cli.cli.output import err_console
from proxyrack_cli.errors import ProxyrackError

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="CLI for the Proxyrack proxy service.",
)


@app.callback()
def root(
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose",
            help="Log outgoing requests (method and URL, without credentials)",
        ),
    ] = False,
    profile: Annotated[
        str | None,
        typer.Option(
            "--profile",
            help="Saved credential profile to use (see `proxyrack profile list`)",
        ),
    ] = None,
) -> None:
    set_verbose(verbose)
    set_profile_name(profile)


app.add_typer(networks_commands.app, name="networks")
app.add_typer(config_commands.app, name="config")
app.add_typer(profile_commands.app, name="profile")
app.add_typer(sessions_commands.app, name="sessions")
app.add_typer(connections_commands.app, name="connections")
app.add_typer(usage_commands.app, name="usage")
app.add_typer(passwords_commands.app, name="passwords")
app.add_typer(subusers_commands.app, name="sub-users")
app.command(name="proxy-url", help="Compose a ready-to-use proxy URL (local only)")(
    proxy_url.proxy_url
)


def main() -> None:
    try:
        app()
    except ProxyrackError as error:
        err_console.print(f"[red]error:[/red] {error}")
        raise SystemExit(1) from None
