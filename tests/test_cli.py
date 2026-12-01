from typer.testing import CliRunner

from proxyrack_cli.cli.main import app

runner = CliRunner()

SAMPLE_SESSIONS = [
    {
        "id": "10001",
        "port": 10001,
        "expireTime": "2024-03-19T14:32:36Z",
        "requestParams": {"autoReplace": "city", "country": "fr", "ttl": "600s"},
        "proxy": {
            "online": True,
            "id": "PRG5SEZ0GY",
            "ip": "88.175.18.203",
            "country": "FR",
            "city": "Briare",
            "isp": "Free SAS",
        },
    }
]


def set_credentials(monkeypatch):
    monkeypatch.setenv("PROXYRACK_USERNAME", "user")
    monkeypatch.setenv("PROXYRACK_API_KEY", "key")


def test_networks_list_table():
    result = runner.invoke(app, ["networks", "list"], env={"COLUMNS": "250"})
    assert result.exit_code == 0
    assert "unmetered.residential.proxyrack.net" in result.output


def test_networks_list_json():
    result = runner.invoke(app, ["networks", "list", "--json"])
    assert result.exit_code == 0
    assert '"mobile"' in result.output


def test_config_set_get_roundtrip():
    result = runner.invoke(app, ["config", "set", "username", "bob"])
    assert result.exit_code == 0
    result = runner.invoke(app, ["config", "get", "username"])
    assert result.exit_code == 0
    assert result.output.strip() == "bob"


def test_config_set_rejects_unknown_key():
    result = runner.invoke(app, ["config", "set", "bogus", "value"])
    assert result.exit_code == 1
    assert "unknown setting" in str(result.exception)


def test_config_get_masks_api_key():
    runner.invoke(app, ["config", "set", "api-key", "supersecret123"])
    result = runner.invoke(app, ["config", "get", "api-key"])
    assert result.exit_code == 0
    assert "supersecret123" not in result.output
    assert "supe" in result.output


def test_config_show_masks_api_key():
    runner.invoke(app, ["config", "set", "api-key", "supersecret123"])
    result = runner.invoke(app, ["config", "show"])
    assert result.exit_code == 0
    assert "supersecret123" not in result.output


def test_config_set_rejects_unknown_network():
    result = runner.invoke(app, ["config", "set", "default-network", "bogus"])
    assert result.exit_code == 1
    assert "unknown network" in str(result.exception)


def test_proxy_url_composes_from_config():
    runner.invoke(app, ["config", "set", "username", "user"])
    runner.invoke(app, ["config", "set", "api-key", "pass"])
    result = runner.invoke(
        app,
        ["proxy-url", "--network", "mobile", "--country", "us", "--session", "s1"],
    )
    assert result.exit_code == 0
    assert "user;session=s1;country=us:pass@mobile.residential.proxyrack.net:9000" in result.output


def test_proxy_url_host_port_format_needs_no_credentials():
    result = runner.invoke(app, ["proxy-url", "--network", "mobile", "--format", "host-port"])
    assert result.exit_code == 0
    assert "mobile.residential.proxyrack.net:9000" in result.output


def test_proxy_url_requires_credentials_for_url_format():
    result = runner.invoke(app, ["proxy-url", "--network", "mobile"])
    assert result.exit_code == 1
    assert "missing credentials" in str(result.exception)


def test_proxy_url_rejects_bad_auto_replace():
    result = runner.invoke(app, ["proxy-url", "--network", "mobile", "--auto-replace", "maybe"])
    assert result.exit_code == 1
    assert "auto-replace" in str(result.exception)


def test_sessions_list_json(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=SAMPLE_SESSIONS)
    result = runner.invoke(app, ["sessions", "list", "--network", "unmetered", "--json"])
    assert result.exit_code == 0
    assert '"expireTime"' in result.output
    assert "10001" in result.output


def test_sessions_list_table(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=SAMPLE_SESSIONS)
    result = runner.invoke(app, ["sessions", "list", "--network", "unmetered"])
    assert result.exit_code == 0
    assert "Briare" in result.output


def test_release_requires_port_or_all(monkeypatch):
    set_credentials(monkeypatch)
    result = runner.invoke(app, ["sessions", "release", "--network", "unmetered"])
    assert result.exit_code == 1
    assert "specify exactly one of" in str(result.exception)


def test_release_rejects_port_and_all_together(monkeypatch):
    set_credentials(monkeypatch)
    result = runner.invoke(
        app, ["sessions", "release", "--network", "unmetered", "--port", "10001", "--all"]
    )
    assert result.exit_code == 1
    assert "specify exactly one of" in str(result.exception)


def test_release_port(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    route = httpx2_mock.get("http://api.proxyrack.net/release").respond(json={"success": True})
    result = runner.invoke(
        app, ["sessions", "release", "--network", "unmetered", "--port", "10001"]
    )
    assert result.exit_code == 0
    assert "Released sticky session on port 10001" in result.output
    assert route.calls.last.request.method == "GET"


def test_sub_users_list_handles_envelope(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("https://app.proxyrack.com/api/u/sub-users").respond(
        json={
            "status": "ok",
            "data": {"sub_users": [{"username": "bob", "email": "b@b.c", "firstName": "Bob"}]},
        }
    )
    result = runner.invoke(app, ["sub-users", "list"])
    assert result.exit_code == 0
    assert "bob" in result.output


def test_sub_users_list_json_passthrough(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    route = httpx2_mock.get("https://app.proxyrack.com/api/u/sub-users").respond(
        json=[{"username": "bob", "email": "b@b.c", "firstName": "Bob"}]
    )
    result = runner.invoke(app, ["sub-users", "list", "--json"])
    assert result.exit_code == 0
    assert '"username"' in result.output
    request = route.calls.last.request
    assert request.headers["X-AUTH-USERNAME"] == "user"


def test_sub_user_delete_needs_confirmation(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    route = httpx2_mock.delete("https://app.proxyrack.com/api/u/sub-users/bob").respond(json={})
    result = runner.invoke(app, ["sub-users", "delete", "bob"], input="n\n")
    assert result.exit_code != 0
    assert route.calls.call_count == 0
    result = runner.invoke(app, ["sub-users", "delete", "bob", "--yes"])
    assert result.exit_code == 0
    assert route.calls.call_count == 1


def test_usage_concurrent_raw_output(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/concurrent").respond(text="40")
    result = runner.invoke(app, ["usage", "concurrent", "--network", "unmetered"])
    assert result.exit_code == 0
    assert "40" in result.output
