import typer

from proxyrack_cli.cli._context import get_profile_name
from proxyrack_cli.cli.output import mask_secret, print_raw, print_table
from proxyrack_cli.config import (
    SETTING_KEYS,
    config_path,
    load_settings,
    resolve_profile,
    save_settings,
)
from proxyrack_cli.errors import ProxyrackError

app = typer.Typer(help="Manage global CLI settings", no_args_is_help=True)


@app.command("set")
def set_cmd(
    key: str = typer.Argument(help=f"One of: {', '.join(SETTING_KEYS)}"),
    value: str = typer.Argument(help="Value to store"),
) -> None:
    """Set a global setting (e.g. timeout)."""
    field = SETTING_KEYS.get(key)
    if field is None:
        raise ProxyrackError(
            f"unknown setting {key!r}; valid keys: {', '.join(SETTING_KEYS)}. "
            "Credentials live in profiles: `proxyrack profile add NAME`."
        )
    try:
        parsed = float(value)
    except ValueError:
        raise ProxyrackError(f"invalid timeout {value!r}; expected seconds") from None
    if parsed <= 0:
        raise ProxyrackError("timeout must be positive")
    settings = load_settings()
    setattr(settings, field, parsed)
    path = save_settings(settings)
    print_raw(f"saved {key} to {path}")


@app.command("get")
def get_cmd(key: str = typer.Argument(help=f"One of: {', '.join(SETTING_KEYS)}")) -> None:
    """Get a global setting."""
    field = SETTING_KEYS.get(key)
    if field is None:
        raise ProxyrackError(
            f"unknown setting {key!r}; valid keys: {', '.join(SETTING_KEYS)}. "
            "Credentials live in profiles: `proxyrack profile add NAME`."
        )
    settings = load_settings()
    print_raw(str(getattr(settings, field)))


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
    key, value = row
    if value is None:
        return "(not set)"
    if key == "profile.api-key":
        return str(value)
    return str(value)
