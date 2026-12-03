from typing import Annotated

import typer

from proxyrack.cli._options import JsonOption
from proxyrack.cli.output import console, mask_secret, print_json, print_table
from proxyrack.config import (
    ProfileStore,
    load_settings,
    resolve_profile,
    validate_profile_name,
)
from proxyrack.errors import ProxyrackError
from proxyrack.networks import NETWORKS

app = typer.Typer(help="Manage saved credential profiles", no_args_is_help=True)


def _prompt_default_network() -> str | None:
    known = ", ".join(sorted(NETWORKS))
    while True:
        entered = typer.prompt(f"Default network ({known}; Enter to skip)", default="")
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
    # Validate before prompting so a bad name fails without any prompt.
    validate_profile_name(name)
    store = ProfileStore()
    existing = store.settings.profiles.get(name)
    if existing is not None and not force:
        typer.confirm(f"Profile {name!r} already exists. Overwrite?", abort=True)
    if username is None and not (existing and existing.username):
        username = typer.prompt("Username")
    if api_key is None and not (existing and existing.api_key):
        api_key = typer.prompt("API key", hide_input=True)
    if default_network is None and existing is None:
        default_network = _prompt_default_network()
    store.add(
        name,
        username=username,
        api_key=api_key,
        default_network=default_network,
        overwrite=force or existing is not None,
    )
    store.save()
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
    store = ProfileStore()
    store.use(name)
    store.save()
    console.print(f"[green]Default profile set to {name}.[/green]")


@app.command("remove")
def remove_cmd(
    name: Annotated[str, typer.Argument(help="Profile name")],
    yes: Annotated[bool, typer.Option("--yes", help="Skip confirmation")] = False,
) -> None:
    """Remove a saved profile."""
    store = ProfileStore()
    # Remove in memory first so unknown/default targets fail before the
    # confirmation prompt; nothing persists until save().
    store.remove(name)
    if not yes:
        typer.confirm(f"Remove profile {name!r}?", abort=True)
    store.save()
    console.print(f"[green]Removed profile {name}.[/green]")
