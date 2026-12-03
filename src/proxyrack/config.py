"""Configuration file handling and layered credential/network resolution.

Resolution order for credentials: CLI flags -> environment variables -> profile.
The selected profile is itself resolved from: --profile flag -> PROXYRACK_PROFILE
-> default_profile setting -> the only profile when exactly one exists.
"""

import os
import re
import tomllib
from contextlib import suppress
from dataclasses import asdict, dataclass, field
from pathlib import Path

import tomli_w
from platformdirs import user_config_dir

from proxyrack.errors import ProxyrackError
from proxyrack.networks import NETWORKS

CONFIG_DIR_ENV = "PROXYRACK_CONFIG_DIR"
ENV_USERNAME = "PROXYRACK_USERNAME"
ENV_API_KEY = "PROXYRACK_API_KEY"
ENV_PROFILE = "PROXYRACK_PROFILE"
CONFIG_FILE_NAME = "config.toml"

PROFILE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


@dataclass
class Profile:
    name: str
    username: str | None = None
    api_key: str | None = None
    default_network: str | None = None


@dataclass
class Settings:
    default_profile: str | None = None
    timeout: float = 30.0
    profiles: dict[str, Profile] = field(default_factory=dict)


def config_dir() -> Path:
    override = os.environ.get(CONFIG_DIR_ENV)
    return Path(override) if override else Path(user_config_dir("proxyrack"))


def config_path() -> Path:
    return config_dir() / CONFIG_FILE_NAME


def load_settings(path: Path | None = None) -> Settings:
    file = path or config_path()
    if not file.exists():
        return Settings()
    try:
        with file.open("rb") as handle:
            data = tomllib.load(handle)
        profiles: dict[str, Profile] = {}
        for name, table in data.get("profiles", {}).items():
            if not isinstance(table, dict):
                continue
            profiles[str(name)] = Profile(
                name=str(name),
                username=_optional_str(table.get("username")),
                api_key=_optional_str(table.get("api_key")),
                default_network=_optional_str(table.get("default_network")),
            )
        return Settings(
            default_profile=_optional_str(data.get("default_profile")),
            timeout=float(data.get("timeout", 30.0)),
            profiles=profiles,
        )
    except (AttributeError, TypeError, ValueError) as exc:
        raise ProxyrackError(f"malformed config file {file}: {exc}") from None


def save_settings(settings: Settings, path: Path | None = None) -> Path:
    file = path or config_path()
    file.parent.mkdir(parents=True, exist_ok=True)
    data: dict = {"timeout": settings.timeout}
    if settings.default_profile is not None:
        data["default_profile"] = settings.default_profile
    if settings.profiles:
        data["profiles"] = {
            name: {
                key: value
                for key, value in asdict(profile).items()
                if key != "name" and value is not None
            }
            for name, profile in settings.profiles.items()
        }
    # The file holds API keys: create the temp sibling owner-only, then swap
    # it in atomically so a crash mid-write cannot leave a torn file.
    tmp = file.with_name(f"{file.name}.{os.getpid()}.tmp")
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as handle:
            tomli_w.dump(data, handle)
        # O_CREAT mode only applies at creation: tighten a reused leftover too.
        os.chmod(tmp, 0o600)
        os.replace(tmp, file)
    finally:
        with suppress(OSError):
            tmp.unlink()
    return file


def validate_profile_name(name: str) -> str:
    if not PROFILE_NAME_PATTERN.match(name):
        raise ProxyrackError(
            f"invalid profile name {name!r}; use letters, digits, '-' or '_' "
            "(must start with a letter or digit)"
        )
    return name


def _unknown_profile_error(name: str, settings: Settings) -> ProxyrackError:
    known = ", ".join(sorted(settings.profiles)) or "(none configured)"
    return ProxyrackError(f"unknown profile {name!r}; known profiles: {known}")


def unknown_setting_error(key: str) -> ProxyrackError:
    return ProxyrackError(
        f"unknown setting {key!r}; valid keys: timeout. "
        "Credentials live in profiles: `proxyrack profile add NAME`."
    )


class ProfileStore:
    """Owns the profile/settings mutation invariants: name and network
    validation, existence checks, the overwrite merge, and the
    default-removal prohibition.

    Mutations act on the in-memory :attr:`settings` only; call :meth:`save`
    to persist, so interactive prompting can happen in between.
    """

    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self.settings = load_settings(path)

    def save(self) -> Path:
        return save_settings(self.settings, self.path)

    def add(
        self,
        name: str,
        username: str | None = None,
        api_key: str | None = None,
        default_network: str | None = None,
        *,
        overwrite: bool = False,
    ) -> Profile:
        """Insert a profile from already-assembled values.

        Omitted (None) fields keep the stored values when overwriting;
        otherwise adding an existing name raises unless ``overwrite``.
        """
        validate_profile_name(name)
        if default_network is not None and default_network not in NETWORKS:
            raise ProxyrackError(
                f"unknown network {default_network!r}; "
                f"known networks: {', '.join(sorted(NETWORKS))}"
            )
        existing = self.settings.profiles.get(name)
        if existing is not None and not overwrite:
            raise ProxyrackError(f"profile {name!r} already exists; pass overwrite to replace it")
        profile = Profile(name=name)
        if existing is not None:
            profile.username = existing.username
            profile.api_key = existing.api_key
            profile.default_network = existing.default_network
        if username is not None:
            profile.username = username
        if api_key is not None:
            profile.api_key = api_key
        if default_network is not None:
            profile.default_network = default_network
        self.settings.profiles[name] = profile
        return profile

    def use(self, name: str) -> None:
        if name not in self.settings.profiles:
            raise _unknown_profile_error(name, self.settings)
        self.settings.default_profile = name

    def remove(self, name: str) -> None:
        if name not in self.settings.profiles:
            raise _unknown_profile_error(name, self.settings)
        if name == self.settings.default_profile:
            raise ProxyrackError(
                f"profile {name!r} is the default profile; switch first with "
                "`proxyrack profile use <other-name>`"
            )
        del self.settings.profiles[name]

    def set(self, key: str, value: float) -> None:
        if key != "timeout":
            raise unknown_setting_error(key)
        self.settings.timeout = value


def resolve_profile(explicit_name: str | None, settings: Settings) -> Profile | None:
    name = explicit_name or os.environ.get(ENV_PROFILE) or settings.default_profile
    if name is not None:
        profile = settings.profiles.get(name)
        if profile is None:
            raise _unknown_profile_error(name, settings)
        return profile
    if len(settings.profiles) == 1:
        return next(iter(settings.profiles.values()))
    if settings.profiles:
        known = ", ".join(sorted(settings.profiles))
        raise ProxyrackError(
            "no profile selected: pass --profile NAME, set PROXYRACK_PROFILE, "
            f"or run `proxyrack profile use NAME` (known profiles: {known})"
        )
    return None


def resolve_credentials(profile: Profile | None) -> tuple[str, str]:
    resolved_username = os.environ.get(ENV_USERNAME) or (profile.username if profile else None)
    resolved_api_key = os.environ.get(ENV_API_KEY) or (profile.api_key if profile else None)
    missing = [
        name
        for name, value in (
            ("username", resolved_username),
            ("api_key", resolved_api_key),
        )
        if not value
    ]
    if missing:
        raise ProxyrackError(
            f"missing credentials: {', '.join(missing)} "
            "(set PROXYRACK_USERNAME/PROXYRACK_API_KEY, "
            "or run `proxyrack profile add`)"
        )
    return str(resolved_username), str(resolved_api_key)


def resolve_network(network: str | None, profile: Profile | None) -> tuple[str, int]:
    key = network or (profile.default_network if profile else None)
    if not key:
        raise ProxyrackError(
            "no proxy network selected: pass --network, or save one with "
            "`proxyrack profile add NAME --default-network <key>` "
            f"(known networks: {', '.join(sorted(NETWORKS))})"
        )
    if key not in NETWORKS:
        raise ProxyrackError(
            f"unknown network {key!r}; known networks: {', '.join(sorted(NETWORKS))}"
        )
    target = NETWORKS[key]
    return target.host, target.port


def _optional_str(value: object) -> str | None:
    return None if value is None else str(value)
