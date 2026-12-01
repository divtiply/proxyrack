"""Process-wide CLI state set by the root callback."""

_verbose = False
_profile_name: str | None = None


def set_verbose(value: bool) -> None:
    global _verbose
    _verbose = value


def is_verbose() -> bool:
    return _verbose


def set_profile_name(value: str | None) -> None:
    global _profile_name
    _profile_name = value


def get_profile_name() -> str | None:
    return _profile_name
