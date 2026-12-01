"""Configuration file handling and layered credential/network resolution.

Resolution order: explicit CLI flags -> environment variables -> config file.
"""

import os
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

import tomli_w
from platformdirs import user_config_dir

from proxyrack_cli.errors import ProxyrackError
from proxyrack_cli.networks import NETWORKS

CONFIG_DIR_ENV = "PROXYRACK_CONFIG_DIR"
ENV_USERNAME = "PROXYRACK_USERNAME"
ENV_API_KEY = "PROXYRACK_API_KEY"
CONFIG_FILE_NAME = "config.toml"

# CLI-facing key -> Settings field
SETTING_KEYS = {
    "username": "username",
    "api-key": "api_key",
    "default-network": "default_network",
    "timeout": "timeout",
}


@dataclass
class Settings:
    username: str | None = None
    api_key: str | None = None
    default_network: str | None = None
    timeout: float = 30.0


def config_dir() -> Path:
    override = os.environ.get(CONFIG_DIR_ENV)
    return Path(override) if override else Path(user_config_dir("proxyrack-cli"))


def config_path() -> Path:
    return config_dir() / CONFIG_FILE_NAME


def load_settings(path: Path | None = None) -> Settings:
    file = path or config_path()
    if not file.exists():
        return Settings()
    with file.open("rb") as handle:
        data = tomllib.load(handle)
    return Settings(
        username=_optional_str(data.get("username")),
        api_key=_optional_str(data.get("api_key")),
        default_network=_optional_str(data.get("default_network")),
        timeout=float(data.get("timeout", 30.0)),
    )


def save_settings(settings: Settings, path: Path | None = None) -> Path:
    file = path or config_path()
    file.parent.mkdir(parents=True, exist_ok=True)
    data = asdict(settings)
    data = {key: value for key, value in data.items() if value is not None}
    with file.open("wb") as handle:
        tomli_w.dump(data, handle)
    return file


def resolve_credentials(
    username: str | None, api_key: str | None, settings: Settings
) -> tuple[str, str]:
    resolved_username = username or os.environ.get(ENV_USERNAME) or settings.username or None
    resolved_api_key = api_key or os.environ.get(ENV_API_KEY) or settings.api_key or None
    if resolved_username is None or resolved_api_key is None:
        missing = [
            name
            for name, value in (
                ("username", resolved_username),
                ("api_key", resolved_api_key),
            )
            if value is None
        ]
        raise ProxyrackError(
            f"missing credentials: {', '.join(missing)} "
            "(pass --username/--api-key, set PROXYRACK_USERNAME/PROXYRACK_API_KEY, "
            "or run `proxyrack config set`)"
        )
    return resolved_username, resolved_api_key


def resolve_network(network: str | None, proxy: str | None, settings: Settings) -> tuple[str, int]:
    if proxy:
        return _parse_proxy(proxy)
    key = network or settings.default_network
    if not key:
        raise ProxyrackError(
            "no proxy network selected: pass --network or --proxy, "
            "or set one with `proxyrack config set default-network <key>` "
            f"(known networks: {', '.join(sorted(NETWORKS))})"
        )
    if key not in NETWORKS:
        raise ProxyrackError(
            f"unknown network {key!r}; known networks: {', '.join(sorted(NETWORKS))}"
        )
    target = NETWORKS[key]
    return target.host, target.port


def _parse_proxy(proxy: str) -> tuple[str, int]:
    host, separator, port_text = proxy.rpartition(":")
    if not separator or not host:
        raise ProxyrackError(f"invalid --proxy {proxy!r}; expected host:port")
    try:
        port = int(port_text)
    except ValueError:
        raise ProxyrackError(f"invalid --proxy {proxy!r}; port must be an integer") from None
    return host, port


def _optional_str(value: object) -> str | None:
    return None if value is None else str(value)
