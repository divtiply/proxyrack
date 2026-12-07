import os
from pathlib import Path

import pytest

from proxyrack.config import (
    Profile,
    ProfileStore,
    Settings,
    load_settings,
    resolve_credentials,
    resolve_network,
    resolve_profile,
    save_settings,
    validate_profile_name,
)
from proxyrack.errors import ProxyrackError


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


def test_load_malformed_toml_raises_clean_error(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text("timeout = [unclosed", encoding="utf-8")
    with pytest.raises(ProxyrackError, match="malformed config file"):
        load_settings(path)


def test_load_non_numeric_timeout_raises_clean_error(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('timeout = "abc"', encoding="utf-8")
    with pytest.raises(ProxyrackError, match="malformed config file"):
        load_settings(path)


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
    assert profile is not None
    assert profile.name == "work"


def test_resolve_profile_env(monkeypatch):
    monkeypatch.setenv("PROXYRACK_PROFILE", "work")
    profile = resolve_profile(None, make_settings())
    assert profile is not None
    assert profile.name == "work"


def test_resolve_profile_flag_wins_over_env(monkeypatch):
    monkeypatch.setenv("PROXYRACK_PROFILE", "work")
    profile = resolve_profile("main", make_settings())
    assert profile is not None
    assert profile.name == "main"


def test_resolve_profile_default_profile_key():
    profile = resolve_profile(None, make_settings())
    assert profile is not None
    assert profile.name == "main"


def test_resolve_profile_single_profile_fallback():
    settings = Settings(profiles={"only": Profile(name="only")})
    profile = resolve_profile(None, settings)
    assert profile is not None
    assert profile.name == "only"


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
    assert resolve_credentials(profile) == ("user", "key")


def test_resolve_credentials_env_overrides_profile(monkeypatch):
    monkeypatch.setenv("PROXYRACK_USERNAME", "env-user")
    monkeypatch.setenv("PROXYRACK_API_KEY", "env-key")
    settings = make_settings()
    profile = resolve_profile(None, settings)
    assert resolve_credentials(profile) == ("env-user", "env-key")


def test_resolve_credentials_missing_raises_with_hint(monkeypatch):
    monkeypatch.delenv("PROXYRACK_USERNAME", raising=False)
    monkeypatch.delenv("PROXYRACK_API_KEY", raising=False)
    with pytest.raises(ProxyrackError, match="missing credentials"):
        resolve_credentials(None)


def test_resolve_network_from_profile():
    settings = make_settings()
    profile = resolve_profile(None, settings)
    host, port = resolve_network(None, profile)
    assert (host, port) == ("mobile.residential.proxyrack.net", 10000)


def test_resolve_network_without_any_selection_raises():
    with pytest.raises(ProxyrackError, match="no proxy network selected"):
        resolve_network(None, None)


def test_resolve_network_unknown_key_raises():
    with pytest.raises(ProxyrackError, match="unknown network"):
        resolve_network("nope", None)


def test_save_settings_failed_write_keeps_old_file(tmp_path, monkeypatch):
    path = tmp_path / "config.toml"
    save_settings(make_settings(), path)
    original = path.read_bytes()

    def broken_dump(data, handle):
        raise OSError("disk full")

    monkeypatch.setattr("proxyrack.config.tomli_w.dump", broken_dump)
    with pytest.raises(OSError, match="disk full"):
        save_settings(make_settings(), path)
    assert path.read_bytes() == original
    assert list(tmp_path.glob("*.tmp")) == []


@pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
def test_save_settings_file_is_owner_only(tmp_path):
    path = save_settings(make_settings(), tmp_path / "config.toml")
    assert path.stat().st_mode & 0o077 == 0


@pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
def test_save_settings_tightens_reused_temp_file(tmp_path):
    path = tmp_path / "config.toml"
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_bytes(b"stale")
    result = save_settings(make_settings(), path)
    assert result.stat().st_mode & 0o077 == 0


def seeded_store(tmp_path) -> ProfileStore:
    path = tmp_path / "config.toml"
    save_settings(make_settings(), path)
    return ProfileStore(path)


def test_store_add_creates_profile_but_needs_save(tmp_path):
    path = tmp_path / "config.toml"
    store = ProfileStore(path)
    profile = store.add("main", username="user", api_key="key", default_network="mobile")
    assert profile == Profile(name="main", username="user", api_key="key", default_network="mobile")
    assert load_settings(path).profiles == {}
    store.save()
    assert load_settings(path).profiles["main"].username == "user"


def test_store_add_fresh_profile_accepts_omitted_fields(tmp_path):
    store = ProfileStore(tmp_path / "config.toml")
    profile = store.add("main")
    assert profile.username is None
    assert profile.api_key is None
    assert profile.default_network is None


def test_store_add_rejects_invalid_name(tmp_path):
    store = ProfileStore(tmp_path / "config.toml")
    with pytest.raises(ProxyrackError, match="invalid profile name"):
        store.add("bad name", username="u", api_key="k")


def test_store_add_rejects_unknown_network(tmp_path):
    store = ProfileStore(tmp_path / "config.toml")
    with pytest.raises(ProxyrackError, match="unknown network"):
        store.add("main", username="u", api_key="k", default_network="bogus")


def test_store_add_existing_profile_requires_overwrite(tmp_path):
    path = tmp_path / "config.toml"
    store = ProfileStore(path)
    store.add("main", username="a", api_key="k1")
    store.save()
    with pytest.raises(ProxyrackError, match="already exists"):
        ProfileStore(path).add("main", username="b", api_key="k2")


def test_store_add_overwrite_keeps_omitted_fields(tmp_path):
    path = tmp_path / "config.toml"
    store = ProfileStore(path)
    store.add("main", username="a", api_key="k1", default_network="mobile")
    store.add("main", username="b", api_key="k2", overwrite=True)
    store.save()
    profile = load_settings(path).profiles["main"]
    assert profile.username == "b"
    assert profile.api_key == "k2"
    assert profile.default_network == "mobile"


def test_store_use_sets_default(tmp_path):
    store = seeded_store(tmp_path)
    store.use("work")
    assert store.settings.default_profile == "work"
    store.save()
    assert load_settings(store.path).default_profile == "work"


def test_store_use_unknown_raises_canonical_message(tmp_path):
    store = seeded_store(tmp_path)
    with pytest.raises(ProxyrackError, match=r"unknown profile 'nope'; known profiles: main, work"):
        store.use("nope")


def test_store_use_unknown_when_empty_says_none_configured(tmp_path):
    store = ProfileStore(tmp_path / "config.toml")
    with pytest.raises(ProxyrackError, match=r"known profiles: \(none configured\)"):
        store.use("nope")


def test_store_remove_deletes_non_default_profile(tmp_path):
    store = seeded_store(tmp_path)
    store.remove("work")
    assert "work" not in store.settings.profiles
    store.save()
    assert "work" not in load_settings(store.path).profiles


def test_store_remove_unknown_raises(tmp_path):
    store = seeded_store(tmp_path)
    with pytest.raises(ProxyrackError, match="unknown profile"):
        store.remove("nope")


def test_store_remove_default_profile_forbidden(tmp_path):
    store = seeded_store(tmp_path)
    with pytest.raises(ProxyrackError, match="is the default profile"):
        store.remove("main")


def test_store_set_timeout(tmp_path):
    store = seeded_store(tmp_path)
    store.set("timeout", 15.0)
    assert store.settings.timeout == 15.0
    store.save()
    assert load_settings(store.path).timeout == 15.0


def test_store_set_rejects_unknown_key(tmp_path):
    store = seeded_store(tmp_path)
    with pytest.raises(ProxyrackError, match="unknown setting"):
        store.set("bogus", 15.0)
