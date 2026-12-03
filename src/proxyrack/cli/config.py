import typer

from proxyrack.cli._context import get_profile_name
from proxyrack.cli.output import mask_secret, print_raw, print_table
from proxyrack.config import (
    ProfileStore,
    config_path,
    load_settings,
    resolve_profile,
    unknown_setting_error,
)
from proxyrack.errors import ProxyrackError

app = typer.Typer(help="Manage global CLI settings", no_args_is_help=True)


@app.command("set")
def set_cmd(
    key: str = typer.Argument(help="One of: timeout"),
    value: str = typer.Argument(help="Value to store"),
) -> None:
    """Set a global setting (e.g. timeout)."""
    if key != "timeout":
        raise unknown_setting_error(key)
    try:
        parsed = float(value)
    except ValueError:
        raise ProxyrackError(f"invalid timeout {value!r}; expected seconds") from None
    if parsed <= 0:
        raise ProxyrackError("timeout must be positive")
    store = ProfileStore()
    store.set(key, parsed)
    path = store.save()
    print_raw(f"saved {key} to {path}")


@app.command("get")
def get_cmd(key: str = typer.Argument(help="One of: timeout")) -> None:
    """Get a global setting."""
    if key != "timeout":
        raise unknown_setting_error(key)
    settings = load_settings()
    print_raw(str(settings.timeout))


@app.command("show")
def show_cmd() -> None:
    """Show the effective configuration."""
    settings = load_settings()
    profile = resolve_profile(get_profile_name(), settings)
    rows: list[tuple[str, object]] = [
        ("timeout", settings.timeout),
        ("default_profile", settings.default_profile),
    ]
    if profile is not None:
        rows += [
            ("profile", profile.name),
            ("profile.username", profile.username),
            ("profile.api-key", mask_secret(profile.api_key) if profile.api_key else None),
            ("profile.default-network", profile.default_network),
        ]
    print_table(
        "Configuration",
        [("Key", lambda row: row[0]), ("Value", lambda row: _display(row))],
        rows,
    )


@app.command("path")
def path_cmd() -> None:
    """Show the config file path."""
    print_raw(str(config_path()))


def _display(row: tuple[str, object]) -> str:
    _, value = row
    if value is None:
        return "(not set)"
    return str(value)
