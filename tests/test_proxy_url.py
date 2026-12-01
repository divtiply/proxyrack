import pytest

from proxyrack_cli.errors import ProxyrackError
from proxyrack_cli.proxy_url import ProxyUrlOptions, compose_proxy_url

HOST = "mobile.residential.proxyrack.net"
PORT = 9000


def test_url_format_with_params_in_documented_order():
    options = ProxyUrlOptions(session="s1", country="us", udp=True)
    url = compose_proxy_url("user", "pass", HOST, PORT, options)
    assert url == f"user;session=s1;country=us;udp=true:pass@{HOST}:{PORT}"


def test_url_format_without_params():
    url = compose_proxy_url("user", "pass", HOST, PORT, ProxyUrlOptions())
    assert url == f"user:pass@{HOST}:{PORT}"


def test_userinfo_format():
    options = ProxyUrlOptions(auto_replace="strict", proxy_uptime="30m")
    value = compose_proxy_url("user", "pass", HOST, PORT, options, fmt="userinfo")
    assert value == "user;autoReplace=strict;proxyUptime=30m:pass"


def test_host_port_user_pass_format():
    options = ProxyUrlOptions(timeout_seconds=60)
    value = compose_proxy_url("user", "pass", HOST, PORT, options, fmt="host-port-user-pass")
    assert value == f"{HOST}:{PORT}:user;timeoutSeconds=60:pass"


def test_host_port_format():
    value = compose_proxy_url("user", "pass", HOST, PORT, ProxyUrlOptions(), fmt="host-port")
    assert value == f"{HOST}:{PORT}"


def test_invalid_format_raises():
    with pytest.raises(ProxyrackError, match="invalid format"):
        compose_proxy_url("u", "p", HOST, PORT, ProxyUrlOptions(), fmt="bogus")


def test_invalid_auto_replace_raises():
    with pytest.raises(ProxyrackError, match="auto-replace"):
        ProxyUrlOptions(auto_replace="maybe").params()


def test_invalid_os_name_raises():
    with pytest.raises(ProxyrackError, match="OS name"):
        ProxyUrlOptions(os_name="Plan 9").params()


def test_invalid_proxy_uptime_raises():
    with pytest.raises(ProxyrackError, match="uptime"):
        ProxyUrlOptions(proxy_uptime="30x").params()


def test_extra_param_without_equals_raises():
    with pytest.raises(ProxyrackError, match="key=value"):
        ProxyUrlOptions(extra_params=["bogus"]).params()


def test_extra_params_are_appended():
    options = ProxyUrlOptions(extra_params=["country=us", "udp=true"])
    assert options.params() == ["country=us", "udp=true"]
