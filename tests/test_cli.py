import importlib.metadata
import json
import re
import sys

import pytest
from typer.testing import CliRunner

from proxyrack.cli._options import make_proxy_control_client
from proxyrack.cli.main import app, main
from proxyrack.cli.output import format_timestamp
from proxyrack.config import load_settings

runner = CliRunner()

# Fixture timestamps asserted on date parts sit mid-day UTC (~10:39Z): the CLI
# renders local time, so late-day UTC fixtures roll past midnight for UTC+
# offsets, and TZ can't be patched cross-platform (Windows ignores TZ env).
SAMPLE_SESSIONS = [
    {
        "id": "sess-main",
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


def test_format_timestamp_passthrough_and_none():
    assert format_timestamp(None) is None
    assert format_timestamp("not-a-date") == "not-a-date"


def set_credentials(monkeypatch):
    monkeypatch.setenv("PROXYRACK_USERNAME", "user")
    monkeypatch.setenv("PROXYRACK_API_KEY", "key")


def add_profile(
    name, *, username=None, api_key=None, default_network=None, force=False, input=None
):
    args = ["profile", "add", name]
    if username is not None:
        args.extend(["--username", username])
    if api_key is not None:
        args.extend(["--api-key", api_key])
    if default_network is not None:
        args.extend(["--default-network", default_network])
    if force:
        args.append("--force")
    return runner.invoke(app, args, input=input)


def test_networks_list_table():
    result = runner.invoke(app, ["networks", "list"], env={"COLUMNS": "250"})
    assert result.exit_code == 0
    assert "unmetered" in result.output
    assert "unmetered.residential.proxyrack.net" not in result.output
    assert "10000" not in result.output
    assert "Available" not in result.output
    assert result.output.index("Mobile") < result.output.index("Global Rotating Datacenter")
    assert result.output.index("global-rotating") < result.output.index("usa-rotating")


def test_networks_list_wide_shows_host(monkeypatch):
    set_credentials(monkeypatch)

    def fake_probe(network, username, api_key):
        return network.key == "global-rotating"

    monkeypatch.setattr("proxyrack.cli.networks._probe_network", fake_probe)
    result = runner.invoke(app, ["networks", "list", "--wide"], env={"COLUMNS": "250"})
    assert result.exit_code == 0
    assert "unmetered.residential.proxyrack.net" in result.output
    assert "Category" in result.output
    assert "yes" in result.output
    assert "no" in result.output


def test_networks_list_json():
    result = runner.invoke(app, ["networks", "list", "--json"])
    assert result.exit_code == 0
    assert '"mobile"' in result.output
    assert '"available": null' in result.output


def test_networks_list_with_availability(monkeypatch):
    set_credentials(monkeypatch)
    calls = []

    def fake_probe(network, username, api_key):
        calls.append(network.key)
        return network.key == "global-rotating"

    monkeypatch.setattr("proxyrack.cli.networks._probe_network", fake_probe)
    result = runner.invoke(app, ["networks", "list"], env={"COLUMNS": "250"})
    assert result.exit_code == 0
    assert len(calls) == 7
    assert "yes" in result.output
    assert "no" in result.output
    assert "availability not checked" not in result.output
    assert "unmetered.residential.proxyrack.net" not in result.output


def test_probe_network_maps_statuses(httpx2_mock):
    from proxyrack.cli.networks import _probe_network
    from proxyrack.networks import NETWORKS

    network = NETWORKS["unmetered"]

    route = httpx2_mock.get("http://api.proxyrack.net/concurrent")
    route.respond(text="40")
    assert _probe_network(network, "u", "k") is True

    route.respond(status_code=407, text="auth")
    assert _probe_network(network, "u", "k") is False

    route.respond(status_code=500, text="boom")
    assert _probe_network(network, "u", "k") is None

    def raise_error(request):
        raise ValueError("boom")

    route.respond(raise_error)
    assert _probe_network(network, "u", "k") is None


def test_config_timeout_roundtrip():
    result = runner.invoke(app, ["config", "set", "timeout", "15"])
    assert result.exit_code == 0
    result = runner.invoke(app, ["config", "get", "timeout"])
    assert result.exit_code == 0
    assert result.output.strip() == "15.0"


def test_config_set_rejects_unknown_key():
    result = runner.invoke(app, ["config", "set", "bogus", "value"])
    assert result.exit_code == 1
    assert "unknown setting" in str(result.exception)


def test_config_set_rejects_credentials_key():
    result = runner.invoke(app, ["config", "set", "username", "bob"])
    assert result.exit_code == 1
    assert "profile add" in str(result.exception)


def test_profile_add_with_flags():
    result = add_profile("main", username="user", api_key="secret123", input="\n")
    assert result.exit_code == 0
    assert load_settings().profiles["main"].default_network is None
    result = runner.invoke(app, ["profile", "list"])
    assert result.exit_code == 0
    assert "user" in result.output
    assert "secret123" not in result.output


def test_profile_add_interactive_missing_values():
    result = add_profile("main", input="user\nsecret123\n\n")
    assert result.exit_code == 0
    result = runner.invoke(app, ["profile", "list"])
    assert "secret123" not in result.output
    assert load_settings().profiles["main"].default_network is None


def test_profile_add_interactive_network_prompt():
    result = add_profile("main", input="user\nsecret123\nnope\nmobile\n")
    assert result.exit_code == 0
    assert load_settings().profiles["main"].default_network == "mobile"


def test_profile_add_cancelled_at_network_prompt_saves_nothing():
    result = add_profile("main", input="user\nsecret123\n")
    assert result.exit_code != 0
    assert load_settings().profiles == {}


def test_profile_add_rejects_bad_name():
    result = add_profile("bad name")
    assert result.exit_code == 1
    assert "invalid profile name" in str(result.exception)


def test_profile_add_rejects_unknown_network():
    result = add_profile("main", username="u", api_key="k", default_network="bogus")
    assert result.exit_code == 1
    assert "unknown network" in str(result.exception)


def test_profile_add_overwrite_needs_confirmation():
    add_profile("main", username="a", api_key="k1", input="\n")
    result = add_profile("main", username="b", api_key="k2", input="n\n")
    assert result.exit_code != 0
    result = add_profile("main", username="b", api_key="k2", force=True, input="\n")
    assert result.exit_code == 0
    result = runner.invoke(app, ["profile", "list"])
    assert "b" in result.output


def test_profile_add_overwrite_keeps_stored_values():
    add_profile("main", username="a", api_key="k1", default_network="mobile")
    result = add_profile("main", username="b", force=True)
    assert result.exit_code == 0
    profile = load_settings().profiles["main"]
    assert profile.username == "b"
    assert profile.api_key == "k1"
    assert profile.default_network == "mobile"


def test_profile_use_sets_default():
    add_profile("main", username="a", api_key="k1", input="\n")
    add_profile("work", username="b", api_key="k2", input="\n")
    result = runner.invoke(app, ["profile", "use", "work"])
    assert result.exit_code == 0
    result = runner.invoke(app, ["profile", "list"])
    assert result.exit_code == 0


def test_profile_use_unknown_fails():
    result = runner.invoke(app, ["profile", "use", "nope"])
    assert result.exit_code == 1
    assert "unknown profile" in str(result.exception)


def test_profile_remove_default_forbidden():
    add_profile("main", username="a", api_key="k1", input="\n")
    add_profile("work", username="b", api_key="k2", input="\n")
    runner.invoke(app, ["profile", "use", "main"])
    result = runner.invoke(app, ["profile", "remove", "main", "--yes"])
    assert result.exit_code == 1
    assert "default profile" in str(result.exception)
    result = runner.invoke(app, ["profile", "remove", "work", "--yes"])
    assert result.exit_code == 0


def test_profile_remove_needs_confirmation():
    add_profile("main", username="a", api_key="k1", input="\n")
    result = runner.invoke(app, ["profile", "remove", "main"], input="n\n")
    assert result.exit_code != 0


def test_single_profile_fallback_and_network_from_profile():
    add_profile("main", username="u", api_key="p", default_network="mobile")
    result = runner.invoke(app, ["proxy-url", "--format", "host-port"])
    assert result.exit_code == 0
    assert "mobile.residential.proxyrack.net:10000" in result.output


def test_profile_flag_selects_network():
    add_profile("main", username="u", api_key="p", default_network="mobile")
    add_profile("work", username="u", api_key="p", default_network="usa-static")
    result = runner.invoke(app, ["--profile", "work", "proxy-url", "--format", "host-port"])
    assert result.exit_code == 0
    assert "usa.static.proxyrack.net:10000" in result.output


def test_profile_env_selects(monkeypatch):
    monkeypatch.setenv("PROXYRACK_PROFILE", "work")
    add_profile("main", username="u", api_key="p", default_network="mobile")
    add_profile("work", username="u", api_key="p", default_network="usa-static")
    result = runner.invoke(app, ["proxy-url", "--format", "host-port"])
    assert result.exit_code == 0
    assert "usa.static.proxyrack.net:10000" in result.output


def test_unknown_profile_flag_fails(monkeypatch):
    set_credentials(monkeypatch)
    result = runner.invoke(app, ["--profile", "nope", "sessions", "list"])
    assert result.exit_code == 1
    assert "unknown profile" in str(result.exception)


def test_config_show_includes_current_profile():
    add_profile("main", username="user", api_key="supersecret123", input="\n")
    runner.invoke(app, ["profile", "use", "main"])
    result = runner.invoke(app, ["config", "show"])
    assert result.exit_code == 0
    assert "user" in result.output
    assert "supersecret123" not in result.output


def test_proxy_url_composes_from_profile():
    add_profile("main", username="user", api_key="pass", default_network="mobile")
    result = runner.invoke(
        app,
        ["proxy-url", "--country", "us", "--session", "s1"],
    )
    assert result.exit_code == 0
    assert "user;session=s1;country=us:pass@mobile.residential.proxyrack.net:10000" in result.output


def test_proxy_url_host_port_format_needs_no_credentials():
    result = runner.invoke(app, ["proxy-url", "--network", "mobile", "--format", "host-port"])
    assert result.exit_code == 0
    assert "mobile.residential.proxyrack.net:10000" in result.output


def test_proxy_url_requires_credentials_for_url_format():
    result = runner.invoke(app, ["proxy-url", "--network", "mobile"])
    assert result.exit_code == 1
    assert "missing credentials" in str(result.exception)


def test_proxy_url_rejects_bad_auto_replace():
    result = runner.invoke(app, ["proxy-url", "--network", "mobile", "--auto-replace", "maybe"])
    assert result.exit_code == 1
    assert "auto-replace" in str(result.exception)


def test_proxy_url_rejects_proxy_id_with_proxy_ip():
    result = runner.invoke(
        app,
        [
            "proxy-url",
            "--network",
            "mobile",
            "--proxy-id",
            "PD50KM5LD0",
            "--proxy-ip",
            "41.43.224.85",
        ],
    )
    assert result.exit_code == 1
    assert "--proxy-id" in str(result.exception)


def test_proxy_url_rejects_bad_geo_db():
    result = runner.invoke(app, ["proxy-url", "--network", "mobile", "--geo-db", "nosuchdb"])
    assert result.exit_code == 1
    assert "geolocation database" in str(result.exception)


def test_sessions_list_json(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=SAMPLE_SESSIONS)
    result = runner.invoke(app, ["sessions", "list", "--network", "unmetered", "--json"])
    assert result.exit_code == 0
    assert '"expireTime"' in result.output
    assert "10001" in result.output


def test_sessions_show_json(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions/10001").respond(
        json=SAMPLE_SESSIONS[0]
    )
    result = runner.invoke(app, ["sessions", "show", "10001", "--network", "unmetered", "--json"])
    assert result.exit_code == 0
    assert '"expireTime"' in result.output


def test_sessions_show_table(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions/10001").respond(
        json=SAMPLE_SESSIONS[0]
    )
    result = runner.invoke(
        app,
        ["sessions", "show", "10001", "--network", "unmetered"],
        env={"COLUMNS": "250"},
    )
    assert result.exit_code == 0
    assert "sess-main" in result.output
    assert "88.175.18.203" in result.output
    assert "Free SAS" in result.output
    assert "2024-03-19" in result.output
    assert "2024-03-19T14:32:36Z" not in result.output


def test_sessions_show_resolves_session_name(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    named = dict(SAMPLE_SESSIONS[0], id="10000-sess-main", port=10000)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=[named])
    result = runner.invoke(
        app,
        ["sessions", "show", "sess-main", "--network", "unmetered"],
        env={"COLUMNS": "250"},
    )
    assert result.exit_code == 0
    assert "sess-main" in result.output
    assert "88.175.18.203" in result.output


def test_sessions_show_unknown_name_fails_cleanly(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=[])
    result = runner.invoke(app, ["sessions", "show", "nope", "--network", "unmetered"])
    assert result.exit_code == 1
    assert "nope" in str(result.exception)


def test_sessions_show_ambiguous_name_fails_cleanly(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    first = dict(SAMPLE_SESSIONS[0], id="10001-sess-main", port=10001)
    second = dict(SAMPLE_SESSIONS[0], id="10002-sess-main", port=10002)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=[first, second])
    result = runner.invoke(app, ["sessions", "show", "sess-main", "--network", "unmetered"])
    assert result.exit_code == 1
    assert "10001-sess-main" in str(result.exception)
    assert "10002-sess-main" in str(result.exception)


def test_sessions_list_unexpected_shape_fails_cleanly(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(
        json={"message": "tunnel hiccup"}
    )
    result = runner.invoke(app, ["sessions", "list", "--network", "unmetered"])
    assert result.exit_code == 1
    assert "unexpected API reply" in str(result.exception)


def test_sessions_show_name_garbage_items_fail_cleanly(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=["junk"])
    result = runner.invoke(app, ["sessions", "show", "nope", "--network", "unmetered"])
    assert result.exit_code == 1
    assert "unexpected API reply" in str(result.exception)


def test_main_prints_raw_payload_on_unexpected_reply(monkeypatch, httpx2_mock, capsys):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=["junk"])
    monkeypatch.setattr(sys, "argv", ["proxyrack", "sessions", "list", "--network", "unmetered"])
    with pytest.raises(SystemExit) as exc_info:
        main()
    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "unexpected API reply" in captured.err
    assert '"junk"' in captured.out


SAMPLE_WHITELIST = [
    {
        "id": "C5Ctf9gOR",
        "ip": "203.0.113.7",
        "label": "office",
        "expiration": {
            "time": "2026-12-02T10:39Z",
            "seconds": 59,
            "unixTimestamp": 1796164795,
        },
    }
]


def test_whitelist_list_table(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/ip-whitelist").respond(json=SAMPLE_WHITELIST)
    result = runner.invoke(
        app, ["whitelist", "list", "--network", "unmetered"], env={"COLUMNS": "250"}
    )
    assert result.exit_code == 0
    assert "C5Ctf9gOR" in result.output
    assert "203.0.113.7" in result.output
    assert "office" in result.output
    assert "2026-12-02" in result.output
    assert "2026-12-02T22:39Z" not in result.output


def test_whitelist_list_json(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/ip-whitelist").respond(json=SAMPLE_WHITELIST)
    result = runner.invoke(app, ["whitelist", "list", "--network", "unmetered", "--json"])
    assert result.exit_code == 0
    assert '"unixTimestamp"' in result.output


def test_whitelist_add_defaults_to_current_ip(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    route = httpx2_mock.post("http://api.proxyrack.net/v1-beta/ip-whitelist").respond(
        json=SAMPLE_WHITELIST[0]
    )
    result = runner.invoke(
        app, ["whitelist", "add", "--expire-time", "86400", "--network", "unmetered"]
    )
    assert result.exit_code == 0
    body = json.loads(route.calls.last.request.content)
    assert body == {"expireTime": "86400"}
    assert "Whitelisted" in result.output
    assert "2026-12-02" in result.output
    assert "2026-12-02T22:39Z" not in result.output


def test_whitelist_add_plain_text_reply_fails_with_payload(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.post("http://api.proxyrack.net/v1-beta/ip-whitelist").respond(text="OK")
    result = runner.invoke(
        app, ["whitelist", "add", "--expire-time", "60", "--network", "unmetered", "--json"]
    )
    assert result.exit_code == 1
    assert "unexpected API reply" in str(result.exception)


def test_passwords_create_plain_text_reply_fails_with_payload(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.post("http://api.proxyrack.net/v1-beta/passwords").respond(text="OK")
    result = runner.invoke(
        app,
        [
            "passwords",
            "create",
            "--label",
            "tmp",
            "--ttl",
            "60",
            "--network",
            "unmetered",
            "--json",
        ],
    )
    assert result.exit_code == 1
    assert "unexpected API reply" in str(result.exception)


def test_whitelist_add_requires_expire_time(monkeypatch):
    set_credentials(monkeypatch)
    result = runner.invoke(app, ["whitelist", "add", "--ip", "1.2.3.4", "--network", "unmetered"])
    assert result.exit_code != 0


def test_whitelist_remove(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.delete("http://api.proxyrack.net/v1-beta/ip-whitelist/C5Ctf9gOR").respond(text="")
    result = runner.invoke(app, ["whitelist", "remove", "C5Ctf9gOR", "--network", "unmetered"])
    assert result.exit_code == 0
    assert "Removed whitelist entry C5Ctf9gOR" in result.output


def test_sessions_list_table(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=SAMPLE_SESSIONS)
    result = runner.invoke(app, ["sessions", "list", "--network", "unmetered"])
    assert result.exit_code == 0
    assert "sess-main" in result.output
    assert "Briare" not in result.output
    assert "Free SAS" not in result.output
    assert "autoReplace=city" not in result.output


def test_sessions_list_narrow_shows_session_names(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    named = dict(SAMPLE_SESSIONS[0], id="10000-grillR2", port=10000)
    unnamed = dict(SAMPLE_SESSIONS[0], id="10001", port=10001)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=[named, unnamed])
    result = runner.invoke(
        app, ["sessions", "list", "--network", "unmetered"], env={"COLUMNS": "250"}
    )
    assert result.exit_code == 0
    assert "grillR2" in result.output
    assert "10000-grillR2" not in result.output


def test_sessions_list_wide_columns(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=SAMPLE_SESSIONS)
    result = runner.invoke(
        app, ["sessions", "list", "--network", "unmetered", "--wide"], env={"COLUMNS": "250"}
    )
    assert result.exit_code == 0
    for expected in (
        "sess-main",
        "Briare",
        "600s",
        "PRG5SEZ0GY",
        "Free SAS",
        "autoReplace=city country=fr ttl=600s",
        "88.175.18.203",
        "2024-03-19",
    ):
        assert expected in result.output
    assert "2024-03-19T14:32:36Z" not in result.output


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


def test_release_port_and_session(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/release").respond(json={"success": True})
    result = runner.invoke(
        app,
        ["sessions", "release", "--network", "unmetered", "--port", "10001", "--session", "mgr"],
    )
    assert result.exit_code == 0
    assert "mgr" in result.output
    assert "10001" in result.output


def test_release_session_requires_port(monkeypatch):
    set_credentials(monkeypatch)
    result = runner.invoke(
        app, ["sessions", "release", "--network", "unmetered", "--session", "mgr"]
    )
    assert result.exit_code == 1
    assert "--session" in str(result.exception)


def test_release_session_rejects_all(monkeypatch):
    set_credentials(monkeypatch)
    result = runner.invoke(
        app,
        [
            "sessions",
            "release",
            "--network",
            "unmetered",
            "--port",
            "10001",
            "--session",
            "mgr",
            "--all",
        ],
    )
    assert result.exit_code == 1
    assert "specify exactly one of" in str(result.exception)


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


def test_usage_threads_raw_output(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/concurrent").respond(text="40")
    result = runner.invoke(app, ["usage", "threads", "--network", "unmetered"])
    assert result.exit_code == 0
    assert "40" in result.output


def test_client_factory_applies_port_and_session(monkeypatch):
    set_credentials(monkeypatch)
    client = make_proxy_control_client("unmetered", port=10001, session="grillR2")
    assert client.port == 10001
    assert client.username.endswith(";session=grillR2")


def test_client_factory_defaults(monkeypatch):
    set_credentials(monkeypatch)
    client = make_proxy_control_client("unmetered")
    assert client.port == 10000
    assert client.username == "user"


def test_usage_stats_session_requires_port(monkeypatch):
    set_credentials(monkeypatch)
    result = runner.invoke(app, ["usage", "stats", "--network", "unmetered", "--session", "mgr"])
    assert result.exit_code == 1
    assert "--session requires --port" in str(result.exception)


def test_usage_stats_port_and_session_rows(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/stats").respond(json=SAMPLE_STATS)
    result = runner.invoke(
        app,
        [
            "usage",
            "stats",
            "--network",
            "unmetered",
            "--port",
            "10001",
            "--session",
            "grillR2",
        ],
        env={"COLUMNS": "250"},
    )
    assert result.exit_code == 0
    assert "grillR2" in result.output
    assert "10001" in result.output


def test_passwords_list_table(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/passwords").respond(
        json=[
            {
                "id": "pw1",
                "label": "ci",
                "expiration": {"time": "2024-03-19T14:32:36Z", "seconds": 120},
            }
        ]
    )
    result = runner.invoke(
        app, ["passwords", "list", "--network", "unmetered"], env={"COLUMNS": "250"}
    )
    assert result.exit_code == 0
    assert "ci" in result.output
    assert "2024-03-19" in result.output
    assert "2024-03-19T14:32:36Z" not in result.output
    assert "120" in result.output


def test_passwords_create_shows_formatted_expiry(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.post("http://api.proxyrack.net/v1-beta/passwords").respond(
        json={
            "id": "pw1",
            "label": "ci-job",
            "password": "secret",
            "expiration": {"time": "2024-03-19T14:32:36Z", "seconds": 300},
        }
    )
    result = runner.invoke(
        app,
        ["passwords", "create", "--label", "ci-job", "--ttl", "300", "--network", "unmetered"],
    )
    assert result.exit_code == 0
    assert "secret" in result.output
    assert "2024-03-19" in result.output
    assert "2024-03-19T14:32:36Z" not in result.output


def test_geo_countries_lines(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/countries").respond(json=["US", "FR", "DE"])
    result = runner.invoke(app, ["geo", "countries", "--network", "unmetered"])
    assert result.exit_code == 0
    assert "US\nFR\nDE" in result.output


def test_geo_cities_json(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    route = httpx2_mock.get("http://api.proxyrack.net/countries/US/cities").respond(
        json=["Dallas", "Chicago"]
    )
    result = runner.invoke(app, ["geo", "cities", "US", "--network", "unmetered", "--json"])
    assert result.exit_code == 0
    assert '"Dallas"' in result.output
    assert route.calls.last.request.url.path == "/countries/US/cities"


def test_geo_isps_lines(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/countries/US/isps").respond(json=["NTT America"])
    result = runner.invoke(app, ["geo", "isps", "US", "--network", "unmetered"])
    assert result.exit_code == 0
    assert "NTT America" in result.output


def test_geo_cities_counts_table(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get(
        "http://api.proxyrack.net/v1-beta/countries/US/cities?includeCount=true"
    ).respond(json={"": {"proxyCount": 249}, "New York": {"proxyCount": 7936}})
    result = runner.invoke(
        app,
        ["geo", "cities", "US", "--counts", "--network", "unmetered"],
        env={"COLUMNS": "250"},
    )
    assert result.exit_code == 0
    assert "New York" in result.output
    assert "7936" in result.output
    assert "—" in result.output


def test_geo_count_raw_number(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/countries/US/count").respond(text="13889")
    result = runner.invoke(app, ["geo", "count", "US", "--network", "unmetered"])
    assert result.exit_code == 0
    assert "13889" in result.output


def test_geo_unknown_country_passthrough(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/countries/XX/count").respond(text="0")
    result = runner.invoke(app, ["geo", "count", "XX", "--network", "unmetered"])
    assert result.exit_code == 0
    assert "0" in result.output


def test_geo_list_unexpected_shape_fails_cleanly(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/countries/US/cities").respond(
        json={"error": "bad gateway"}
    )
    result = runner.invoke(app, ["geo", "cities", "US", "--network", "unmetered"])
    assert result.exit_code == 1
    assert "unexpected API reply" in str(result.exception)


def test_geo_counts_unexpected_shape_fails_cleanly(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get(
        "http://api.proxyrack.net/v1-beta/countries/US/cities?includeCount=true"
    ).respond(json=["Dallas", "Chicago"])
    result = runner.invoke(app, ["geo", "cities", "US", "--counts", "--network", "unmetered"])
    assert result.exit_code == 1
    assert "unexpected API reply" in str(result.exception)


SAMPLE_STATS = {
    "bandwidth": {"allowed": 62500000, "usage": 1024000},
    "concurrent": 3,
    "dedicatedPortLimit": 0,
    "interval": {"seconds": 60, "timestamp": 1767206400},
    "ipinfo": {
        "city": "Briare",
        "country": "FR",
        "fingerprint": {"osName": "Linux"},
        "ip": "88.175.18.203",
        "isp": "Free SAS",
        "online": True,
        "proxyId": "PR2XUV7DVH",
    },
    "release": {"count": 12, "limit": 2500},
    "requestParams": {"country": "fr"},
    "stickyPortLimit": 100000,
    "threadLimit": 250,
    "transferGB": {"bytesAllowed": 10**10, "bytesUsed": 5 * 10**9, "limit": "50%", "usage": "25%"},
}


def test_usage_stats_extended_table(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/stats").respond(json=SAMPLE_STATS)
    result = runner.invoke(
        app, ["usage", "stats", "--network", "unmetered"], env={"COLUMNS": "250"}
    )
    assert result.exit_code == 0
    for expected in (
        "Thread usage",
        "Thread limit",
        "12",
        "2500",
        "Sticky port limit",
        "100000",
        "62.5 MB (62500000)",
        "1.0 MB (1024000)",
        "10.0 GB (10000000000)",
        "5.0 GB (5000000000)",
        "25% / 50%",
        "88.175.18.203",
        "FR, Briare",
        "Free SAS",
        "Linux",
        "online",
        "Proxy ID",
        "PR2XUV7DVH",
        "Expires at",
        "Expires in (seconds)",
        "country=fr",
    ):
        assert expected in result.output
    assert "full payload" not in result.output


def test_usage_stats_minimal_payload(monkeypatch, httpx2_mock):
    set_credentials(monkeypatch)
    httpx2_mock.get("http://api.proxyrack.net/stats").respond(
        json={"release": {"count": 0, "limit": 2500}}
    )
    result = runner.invoke(
        app, ["usage", "stats", "--network", "unmetered"], env={"COLUMNS": "250"}
    )
    assert result.exit_code == 0
    assert "Releases used" in result.output
    assert "Bandwidth" not in result.output


def test_version_command_and_flag():
    expected_version = importlib.metadata.version("proxyrack")
    pattern = (
        rf"proxyrack {re.escape(expected_version)} "
        r"\([a-z]+ \d+\.\d+\.\d+, [a-z]+-[a-z0-9_]+\)\n"
    )
    for args in (["version"], ["--version"]):
        result = runner.invoke(app, args)
        assert result.exit_code == 0, result.output
        assert re.fullmatch(pattern, result.output), result.output
