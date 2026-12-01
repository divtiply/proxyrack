from typing import Annotated

import typer

from proxyrack_cli.cli._options import JsonOption
from proxyrack_cli.cli.output import console, mask_secret, print_json, print_table
from proxyrack_cli.config import (
    Profile,
    load_settings,
    resolve_profile,
    save_settings,
    validate_profile_name,
)
from proxyrack_cli.errors import ProxyrackError
from proxyrack_cli.networks import NETWORKS

app = typer.Typer(help="Manage saved credential profiles", no_args_is_help=True)


def _prompt_default_network() -> str | None:
    known = ", ".join(sorted(NETWORKS))
    while True:
        try:
            entered = typer.prompt(f"Default network ({known}; Enter to skip)", default="")
        except typer.Abort:
            return None  # non-interactive stdin: skip instead of crashing
        if not entered:
            return None
        if entered in NETWORKS:
            return entered
        console.print(f"[red]unknown network {entered!r}; known networks: {known}[/red]")


@app.command("add")
def add_cmd(
    name: Annotated[str, typer.Argument(help="Profile name")],
    username: Annotated[str | None, typer.Option("--username")] = None,
    api_key: Annotated[str | None, typer.Option("--api-key")] = None,
    default_network: Annotated[
        str | None, typer.Option("--default-network", help="Default network for this profile")
    ] = None,
    force: Annotated[
        bool, typer.Option("--force", help="Overwrite an existing profile without asking")
    ] = False,
) -> None:
    """Save credentials for an account as a named profile.

    Missing values are prompted for (default network: Enter to skip). When
    overwriting an existing profile, omitted options keep the stored values.
    """
    validate_profile_name(name)
    settings = load_settings()
    existing = settings.profiles.get(name)
    if existing is not None and not force:
        typer.confirm(f"Profile {name!r} already exists. Overwrite?", abort=True)
    if default_network is not None and default_network not in NETWORKS:
        raise ProxyrackError(
            f"unknown network {default_network!r}; known networks: {', '.join(sorted(NETWORKS))}"
        )
    if username is None:
        username = existing.username if existing and existing.username else typer.prompt("Username")
    if api_key is None:
        api_key = (
            existing.api_key
            if existing and existing.api_key
            else typer.prompt("API key", hide_input=True)
        )
    if default_network is None:
        default_network = existing.default_network if existing else _prompt_default_network()
    settings.profiles[name] = Profile(
        name=name, username=username, api_key=api_key, default_network=default_network
    )
    save_settings(settings)
    console.print(f"[green]Profile {name} saved.[/green]")


@app.command("list")
def list_cmd(json_output: JsonOption = False) -> None:
    """List saved profiles."""
    settings = load_settings()
    profiles = [settings.profiles[name] for name in sorted(settings.profiles)]
    if json_output:
        print_json(
            [
                {
                    "name": profile.name,
                    "username": profile.username,
                    "api_key": mask_secret(profile.api_key) if profile.api_key else None,
                    "default_network": profile.default_network,
                    "default": profile.name == settings.default_profile,
                }
                for profile in profiles
            ]
        )
        return
    print_table(
        "Profiles",
        [
            ("Name", lambda p: p.name),
            ("Username", lambda p: p.username),
            ("API key", lambda p: mask_secret(p.api_key) if p.api_key else None),
            ("Default network", lambda p: p.default_network),
            ("Default", lambda p: p.name == settings.default_profile),
        ],
        profiles,
    )


@app.command("show")
def show_cmd(
    name: Annotated[str | None, typer.Argument(help="Profile name (default: current)")] = None,
    json_output: JsonOption = False,
) -> None:
    """Show details of a profile (default: current)."""
    settings = load_settings()
    profile = resolve_profile(name, settings)
    if profile is None:
        raise ProxyrackError("no profile to show: add one with `proxyrack profile add NAME`")
    if json_output:
        print_json(
            {
                "name": profile.name,
                "username": profile.username,
                "api_key": mask_secret(profile.api_key) if profile.api_key else None,
                "default_network": profile.default_network,
                "default": profile.name == settings.default_profile,
            }
        )
        return
    print_table(
        f"Profile {profile.name}",
        [
            ("Username", lambda _: profile.username),
            ("API key", lambda _: mask_secret(profile.api_key) if profile.api_key else None),
            ("Default network", lambda _: profile.default_network),
            ("Default", lambda _: profile.name == settings.default_profile),
        ],
        [profile],
    )


@app.command("use")
def use_cmd(name: Annotated[str, typer.Argument(help="Profile name")]) -> None:
    """Set the default profile."""
    settings = load_settings()
    if name not in settings.profiles:
        known = ", ".join(sorted(settings.profiles)) or "(none configured)"
        raise ProxyrackError(f"unknown profile {name!r}; known profiles: {known}")
    settings.default_profile = name
    save_settings(settings)
    console.print(f"[green]Default profile set to {name}.[/green]")


@app.command("remove")
def remove_cmd(
    name: Annotated[str, typer.Argument(help="Profile name")],
    yes: Annotated[bool, typer.Option("--yes", help="Skip confirmation")] = False,
) -> None:
    """Remove a saved profile."""
    settings = load_settings()
    if name not in settings.profiles:
        known = ", ".join(sorted(settings.profiles)) or "(none configured)"
        raise ProxyrackError(f"unknown profile {name!r}; known profiles: {known}")
    if name == settings.default_profile:
        raise ProxyrackError(
            f"profile {name!r} is the default profile; switch first with "
            "`proxyrack profile use <other-name>`"
        )
    if not yes:
        typer.confirm(f"Remove profile {name!r}?", abort=True)
    del settings.profiles[name]
    save_settings(settings)
    console.print(f"[green]Removed profile {name}.[/green]")
