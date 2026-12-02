import tomllib
from pathlib import Path

import proxyrack

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_version_sources_agree():
    with open(REPO_ROOT / "pyproject.toml", "rb") as handle:
        manifest = tomllib.load(handle)
    with open(REPO_ROOT / "uv.lock", "rb") as handle:
        lock = tomllib.load(handle)
    entry = next(p for p in lock["package"] if p["name"] == "proxyrack")
    assert proxyrack.__version__ == manifest["project"]["version"] == entry["version"]
