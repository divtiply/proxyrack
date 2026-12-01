from pathlib import Path

import pytest

from proxyrack_cli.config import (
    Settings,
    load_settings,
    resolve_credentials,
    resolve_network,
    save_settings,
)
from proxyrack_cli.errors import ProxyrackError


def test_load_missing_settings_returns_defaults(tmp_path):
    settings = load_settings(tmp_path / "absent.toml")
    assert settings == Settings()


def test_save_and_load_roundtrip(tmp_path):
    path = Path(tmp_path) / "nested" / "config.toml"
    save_settings(
        Settings(username="user", api_key="key", default_network="mobile", timeout=12.5),
        path,
    )
    settings = load_settings(path)
    assert settings.username == "user"
    assert settings.api_key == "key"
    assert settings.default_network == "mobile"
    assert settings.timeout == 12.5


def test_resolve_network_proxy_override():
    host, port = resolve_network("unmetered", "example.com:8080", Settings())
    assert (host, port) == ("example.com", 8080)


def test_resolve_network_default_network_from_settings():
    host, port = resolve_network(None, None, Settings(default_network="mobile"))
    assert (host, port) == ("mobile.residential.proxyrack.net", 9000)


def test_resolve_network_without_any_selection_raises():
    with pytest.raises(ProxyrackError, match="no proxy network selected"):
        resolve_network(None, None, Settings())


def test_resolve_network_unknown_key_raises():
    with pytest.raises(ProxyrackError, match="unknown network"):
        resolve_network("nope", None, Settings())


def test_resolve_credentials_env_wins_over_settings(monkeypatch):
    monkeypatch.setenv("PROXYRACK_USERNAME", "env-user")
    monkeypatch.setenv("PROXYRACK_API_KEY", "env-key")
    username, api_key = resolve_credentials(
        None, None, Settings(username="file-user", api_key="file-key")
    )
    assert (username, api_key) == ("env-user", "env-key")


def test_resolve_credentials_flags_win_over_env(monkeypatch):
    monkeypatch.setenv("PROXYRACK_USERNAME", "env-user")
    username, _ = resolve_credentials("flag-user", "key", Settings())
    assert username == "flag-user"


def test_resolve_credentials_missing_raises_with_hint():
    with pytest.raises(ProxyrackError, match="missing credentials"):
        resolve_credentials(None, None, Settings())
