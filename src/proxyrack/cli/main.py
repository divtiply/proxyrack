import platform
import sys
from typing import Annotated

import typer

from proxyrack import __version__
from proxyrack.cli import (
    config as config_commands,
)
from proxyrack.cli import (
    connections as connections_commands,
)
from proxyrack.cli import (
    geo as geo_commands,
)
from proxyrack.cli import (
    networks as networks_commands,
)
from proxyrack.cli import (
    passwords as passwords_commands,
)
from proxyrack.cli import (
    profile as profile_commands,
)
from proxyrack.cli import (
    proxy_url,
)
from proxyrack.cli import (
    sessions as sessions_commands,
)
from proxyrack.cli import (
    subusers as subusers_commands,
)
from proxyrack.cli import (
    usage as usage_commands,
)
from proxyrack.cli import (
    whitelist as whitelist_commands,
)
from proxyrack.cli._context import set_profile_name, set_verbose
from proxyrack.cli.output import err_console, print_json, print_raw
from proxyrack.errors import ProxyrackError

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="CLI for the Proxyrack proxy service.",
)


def _version_line() -> str:
    return (
        f"proxyrack {__version__} "
        f"({sys.implementation.name} {platform.python_version()}, "
        f"{platform.system().lower()}-{platform.machine().lower()})"
    )


def _version_callback(value: bool) -> None:
    if value:
        print_raw(_version_line())
        raise typer.Exit()


@app.callback()
def root(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_version_callback,
            is_eager=True,
            help="Show the CLI version and exit",
        ),
    ] = False,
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


# Proxy-Control API
app.add_typer(sessions_commands.app, name="sessions")
app.add_typer(connections_commands.app, name="connections")
app.add_typer(geo_commands.app, name="geo")
app.add_typer(usage_commands.app, name="usage")
app.add_typer(passwords_commands.app, name="passwords")
app.add_typer(whitelist_commands.app, name="whitelist")
# Account API
app.add_typer(subusers_commands.app, name="sub-users")
# Local registry and setup
app.add_typer(networks_commands.app, name="networks")
app.add_typer(profile_commands.app, name="profile")
app.add_typer(config_commands.app, name="config")


def version_command() -> None:
    print_raw(_version_line())


app.command(name="proxy-url", help="Compose a ready-to-use proxy URL (local only)")(
    proxy_url.proxy_url
)
app.command(name="version", help="Show the CLI version (local only)")(version_command)


def main() -> None:
    try:
        app()
    except ProxyrackError as error:
        err_console.print(f"[red]error:[/red] {error}")
        if error.raw is not None:
            print_json(error.raw)
        raise SystemExit(1) from None
