import typer

from proxyrack_cli.cli.output import print_raw, print_table
from proxyrack_cli.config import (
    SETTING_KEYS,
    config_path,
    load_settings,
    save_settings,
)
from proxyrack_cli.errors import ProxyrackError
from proxyrack_cli.networks import NETWORKS

app = typer.Typer(help="Manage CLI configuration", no_args_is_help=True)


@app.command("set")
def set_cmd(
    key: str = typer.Argument(help=f"One of: {', '.join(SETTING_KEYS)}"),
    value: str = typer.Argument(help="Value to store"),
) -> None:
    field = SETTING_KEYS.get(key)
    if field is None:
        raise ProxyrackError(f"unknown setting {key!r}; valid keys: {', '.join(SETTING_KEYS)}")
    if field == "default_network" and value not in NETWORKS:
        raise ProxyrackError(
            f"unknown network {value!r}; known networks: {', '.join(sorted(NETWORKS))}"
        )
    if field == "timeout":
        try:
            parsed = float(value)
        except ValueError:
            raise ProxyrackError(f"invalid timeout {value!r}; expected seconds") from None
        if parsed <= 0:
            raise ProxyrackError("timeout must be positive")
    settings = load_settings()
    setattr(settings, field, float(value) if field == "timeout" else value)
    path = save_settings(settings)
    print_raw(f"saved {key} to {path}")


@app.command("get")
def get_cmd(key: str = typer.Argument(help=f"One of: {', '.join(SETTING_KEYS)}")) -> None:
    field = SETTING_KEYS.get(key)
    if field is None:
        raise ProxyrackError(f"unknown setting {key!r}; valid keys: {', '.join(SETTING_KEYS)}")
    settings = load_settings()
    value = getattr(settings, field)
    if value is None:
        print_raw("(not set)")
        return
    if field == "api_key":
        print_raw(_mask(str(value)))
        return
    print_raw(str(value))


@app.command("show")
def show_cmd() -> None:
    settings = load_settings()
    rows = [(key, getattr(settings, field)) for key, field in SETTING_KEYS.items()]
    print_table(
        "Configuration",
        [("Key", lambda row: row[0]), ("Value", lambda row: _display(row))],
        rows,
    )


@app.command("path")
def path_cmd() -> None:
    print_raw(str(config_path()))


def _display(row: tuple[str, object]) -> str:
    key, value = row
    if value is None:
        return "(not set)"
    if key == "api-key":
        return _mask(str(value))
    return str(value)


def _mask(value: str) -> str:
    if len(value) <= 4:
        return "…"
    return value[:4] + "…"
