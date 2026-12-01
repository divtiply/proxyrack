from pathlib import Path

import pytest

from proxyrack_cli.config import (
    Profile,
    Settings,
    load_settings,
    resolve_credentials,
    resolve_network,
    resolve_profile,
    save_settings,
    validate_profile_name,
)
from proxyrack_cli.errors import ProxyrackError


def make_settings() -> Settings:
    return Settings(
        default_profile="main",
        timeout=12.5,
        profiles={
            "main": Profile(name="main", username="user", api_key="key", default_network="mobile"),
            "work": Profile(name="work", username="w", api_key="wk"),
        },
    )


def test_load_missing_settings_returns_defaults(tmp_path):
    assert load_settings(tmp_path / "absent.toml") == Settings()


def test_save_and_load_roundtrip(tmp_path):
    path = Path(tmp_path) / "nested" / "config.toml"
    save_settings(make_settings(), path)
    settings = load_settings(path)
    assert settings.default_profile == "main"
    assert settings.timeout == 12.5
    assert settings.profiles["main"].username == "user"
    assert settings.profiles["main"].api_key == "key"
    assert settings.profiles["main"].default_network == "mobile"
    assert settings.profiles["work"].default_network is None


def test_validate_profile_name():
    assert validate_profile_name("Main_1-x") == "Main_1-x"
    with pytest.raises(ProxyrackError):
        validate_profile_name("-x")
    with pytest.raises(ProxyrackError):
        validate_profile_name("has space")


def test_resolve_profile_explicit_flag():
    profile = resolve_profile("work", make_settings())
    assert profile is not None and profile.name == "work"


def test_resolve_profile_env(monkeypatch):
    monkeypatch.setenv("PROXYRACK_PROFILE", "work")
    profile = resolve_profile(None, make_settings())
    assert profile is not None and profile.name == "work"


def test_resolve_profile_flag_wins_over_env(monkeypatch):
    monkeypatch.setenv("PROXYRACK_PROFILE", "work")
    profile = resolve_profile("main", make_settings())
    assert profile is not None and profile.name == "main"


def test_resolve_profile_default_profile_key():
    profile = resolve_profile(None, make_settings())
    assert profile is not None and profile.name == "main"


def test_resolve_profile_single_profile_fallback():
    settings = Settings(profiles={"only": Profile(name="only")})
    profile = resolve_profile(None, settings)
    assert profile is not None and profile.name == "only"


def test_resolve_profile_multiple_without_selection_raises():
    settings = make_settings()
    settings.default_profile = None
    with pytest.raises(ProxyrackError, match="no profile selected"):
        resolve_profile(None, settings)


def test_resolve_profile_unknown_raises():
    with pytest.raises(ProxyrackError, match="unknown profile"):
        resolve_profile("nope", make_settings())


def test_resolve_profile_none_when_no_profiles():
    assert resolve_profile(None, Settings()) is None


def test_resolve_credentials_profile_used_when_no_env(monkeypatch):
    monkeypatch.delenv("PROXYRACK_USERNAME", raising=False)
    monkeypatch.delenv("PROXYRACK_API_KEY", raising=False)
    settings = make_settings()
    profile = resolve_profile(None, settings)
    assert resolve_credentials(None, None, settings, profile) == ("user", "key")


def test_resolve_credentials_env_overrides_profile(monkeypatch):
    monkeypatch.setenv("PROXYRACK_USERNAME", "env-user")
    monkeypatch.setenv("PROXYRACK_API_KEY", "env-key")
    settings = make_settings()
    profile = resolve_profile(None, settings)
    assert resolve_credentials(None, None, settings, profile) == ("env-user", "env-key")


def test_resolve_credentials_flags_win_over_env(monkeypatch):
    monkeypatch.setenv("PROXYRACK_USERNAME", "env-user")
    username, _ = resolve_credentials("flag-user", "key", make_settings(), None)
    assert username == "flag-user"


def test_resolve_credentials_missing_raises_with_hint(monkeypatch):
    monkeypatch.delenv("PROXYRACK_USERNAME", raising=False)
    monkeypatch.delenv("PROXYRACK_API_KEY", raising=False)
    with pytest.raises(ProxyrackError, match="missing credentials"):
        resolve_credentials(None, None, Settings(), None)


def test_resolve_network_proxy_override():
    host, port = resolve_network("unmetered", "example.com:8080", make_settings(), None)
    assert (host, port) == ("example.com", 8080)


def test_resolve_network_from_profile():
    settings = make_settings()
    profile = resolve_profile(None, settings)
    host, port = resolve_network(None, None, settings, profile)
    assert (host, port) == ("mobile.residential.proxyrack.net", 9000)


def test_resolve_network_without_any_selection_raises():
    settings = Settings(profiles={"a": Profile(name="a")})
    with pytest.raises(ProxyrackError, match="no proxy network selected"):
        resolve_network(None, None, settings, None)


def test_resolve_network_unknown_key_raises():
    with pytest.raises(ProxyrackError, match="unknown network"):
        resolve_network("nope", None, make_settings(), None)
