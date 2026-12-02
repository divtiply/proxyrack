import pytest

from proxyrack.errors import ProxyrackError
from proxyrack.proxy_url import ProxyUrlOptions, compose_proxy_url

HOST = "mobile.residential.proxyrack.net"
PORT = 10000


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


def test_proxy_id_becomes_param():
    assert ProxyUrlOptions(proxy_id="PD50KM5LD0").params() == ["proxyId=PD50KM5LD0"]


def test_proxy_ip_becomes_param():
    assert ProxyUrlOptions(proxy_ip="41.43.224.85").params() == ["proxyIp=41.43.224.85"]


def test_proxy_id_and_proxy_ip_together_raise():
    with pytest.raises(ProxyrackError, match="either --proxy-id or --proxy-ip"):
        ProxyUrlOptions(proxy_id="PD50KM5LD0", proxy_ip="41.43.224.85").params()


def test_geo_db_becomes_param():
    assert ProxyUrlOptions(geo_db="ipinfo").params() == ["geoDb=ipinfo"]


def test_invalid_geo_db_raises():
    with pytest.raises(ProxyrackError, match="geolocation database"):
        ProxyUrlOptions(geo_db="nosuchdb").params()


def test_extra_param_without_equals_raises():
    with pytest.raises(ProxyrackError, match="key=value"):
        ProxyUrlOptions(extra_params=["bogus"]).params()


def test_extra_params_are_appended():
    options = ProxyUrlOptions(extra_params=["country=us", "udp=true"])
    assert options.params() == ["country=us", "udp=true"]


def test_password_is_percent_encoded_in_url_format():
    options = ProxyUrlOptions(session="s1")
    url = compose_proxy_url("user", "p@ss:word", HOST, PORT, options)
    assert url == f"user;session=s1:p%40ss%3Aword@{HOST}:{PORT}"


def test_credentials_are_encoded_in_other_credential_formats():
    value = compose_proxy_url("user", "p@ss word", HOST, PORT, ProxyUrlOptions(), fmt="userinfo")
    assert value == "user:p%40ss%20word"
    value = compose_proxy_url(
        "user", "p@ss word", HOST, PORT, ProxyUrlOptions(), fmt="host-port-user-pass"
    )
    assert value == f"{HOST}:{PORT}:user:p%40ss%20word"
