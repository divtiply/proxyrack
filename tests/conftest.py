import pytest

from proxyrack_cli.config import CONFIG_DIR_ENV


@pytest.fixture(autouse=True)
def isolated_config(monkeypatch, tmp_path):
    monkeypatch.setenv(CONFIG_DIR_ENV, str(tmp_path / "config"))
    monkeypatch.delenv("PROXYRACK_USERNAME", raising=False)
    monkeypatch.delenv("PROXYRACK_API_KEY", raising=False)
    monkeypatch.delenv("PROXYRACK_PROFILE", raising=False)
