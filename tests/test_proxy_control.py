import json

import pytest

from proxyrack.errors import ApiError, ProxyrackError
from proxyrack.proxy_control import ProxyControlClient, build_proxy_url

SAMPLE_SESSIONS = [
    {
        "id": "10000",
        "port": 10000,
        "expireTime": "2024-03-19T14:23:38Z",
        "requestParams": {"autoReplace": "none", "ttl": "60s"},
        "proxy": {"online": True, "id": ""},
    },
    {
        "id": "10001",
        "port": 10001,
        "expireTime": "2024-03-19T14:32:36Z",
        "requestParams": {
            "autoReplace": "city",
            "country": "fr",
            "timeout": "15s",
            "ttl": "600s",
        },
        "proxy": {
            "online": True,
            "id": "PRG5SEZ0GY",
            "ip": "88.175.18.203",
            "country": "FR",
            "city": "Briare",
            "isp": "Free SAS",
        },
    },
]


def make_client() -> ProxyControlClient:
    return ProxyControlClient("user", "key", "unmetered.residential.proxyrack.net", 10000)


def test_build_proxy_url_quotes_special_characters():
    url = build_proxy_url("user;country=us", "p@ss", "host.example", 1000)
    assert url == "http://user%3Bcountry%3Dus:p%40ss@host.example:1000"


def test_list_sessions_returns_models(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=SAMPLE_SESSIONS)
    with make_client() as client:
        sessions = client.list_sessions()
    assert [session.id for session in sessions] == ["10000", "10001"]
    assert sessions[1].proxy is not None
    assert sessions[1].proxy.country == "FR"


def test_list_sessions_rejects_non_list_reply_and_carries_raw(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(
        json={"message": "tunnel hiccup"}
    )
    with make_client() as client, pytest.raises(ProxyrackError) as exc_info:
        client.list_sessions()
    assert "unexpected API reply" in str(exc_info.value)
    assert exc_info.value.raw == {"message": "tunnel hiccup"}


def test_list_sessions_rejects_garbage_item(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions").respond(json=["junk"])
    with make_client() as client, pytest.raises(ProxyrackError) as exc_info:
        client.list_sessions()
    assert "unexpected API reply" in str(exc_info.value)
    assert exc_info.value.raw == ["junk"]


def test_list_ip_whitelist(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/ip-whitelist").respond(json=[])
    with make_client() as client:
        assert client.list_ip_whitelist() == []


def test_add_ip_whitelist_sends_json_body(httpx2_mock):
    route = httpx2_mock.post("http://api.proxyrack.net/v1-beta/ip-whitelist").respond(
        json={"id": "abc", "ip": "1.2.3.4"}
    )
    with make_client() as client:
        added = client.add_ip_whitelist(ip="1.2.3.4", label="x", expire_time="86400")
    assert added.id == "abc"
    assert added.ip == "1.2.3.4"
    body = json.loads(route.calls.last.request.content)
    assert body == {"ip": "1.2.3.4", "label": "x", "expireTime": "86400"}


def test_add_ip_whitelist_omits_absent_fields(httpx2_mock):
    route = httpx2_mock.post("http://api.proxyrack.net/v1-beta/ip-whitelist").respond(
        json={"id": "abc"}
    )
    with make_client() as client:
        client.add_ip_whitelist(ip=None, label=None, expire_time="60")
    body = json.loads(route.calls.last.request.content)
    assert body == {"expireTime": "60"}


def test_delete_ip_whitelist(httpx2_mock):
    route = httpx2_mock.delete("http://api.proxyrack.net/v1-beta/ip-whitelist/abc").respond(text="")
    with make_client() as client:
        assert client.delete_ip_whitelist("abc") == ""
    assert route.calls.last.request.method == "DELETE"


def test_session_info_fetches_by_identifier(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions/sess-main").respond(
        json=SAMPLE_SESSIONS[1]
    )
    with make_client() as client:
        session = client.session_info("sess-main")
    assert session.id == "10001"
    assert session.proxy is not None
    assert session.proxy.ip == "88.175.18.203"


def test_session_info_rejects_non_dict_reply(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/sessions/sess-main").respond(json=[])
    with make_client() as client, pytest.raises(ProxyrackError) as exc_info:
        client.session_info("sess-main")
    assert "unexpected API reply" in str(exc_info.value)
    assert exc_info.value.raw == []


def test_release_sends_get(httpx2_mock):
    route = httpx2_mock.get("http://api.proxyrack.net/release").respond(json={"success": True})
    with make_client() as client:
        raw = client.release()
    assert raw == {"success": True}
    assert route.calls.last.request.method == "GET"


def test_release_all(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/release_all").respond(json={"success": True})
    with make_client() as client:
        assert client.release_all() == {"success": True}


def test_concurrent_parses_plain_text(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/concurrent").respond(text="40")
    with make_client() as client:
        assert client.concurrent() == 40


def test_rate_limit_error_includes_retry_after(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/concurrent").respond(
        status_code=429,
        headers={"Retry-After": "30"},
        json={"message": "too many requests"},
    )
    with make_client() as client, pytest.raises(ApiError) as exc_info:
        client.concurrent()
    assert exc_info.value.status_code == 429
    assert exc_info.value.retry_after == "30"
    assert "retry after 30s" in str(exc_info.value)


def test_api_error_appends_hint_for_custom_codes():
    error = ApiError(467, "limit exceeded")
    assert "hourly release limit" in str(error)


def test_thread_limit_error_shows_hint_and_retry_after(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/concurrent").respond(
        status_code=466,
        headers={"Retry-After": "5"},
        json={"message": "too many requests"},
    )
    with make_client() as client, pytest.raises(ApiError) as exc_info:
        client.concurrent()
    message = str(exc_info.value)
    assert "thread limit" in message
    assert "retry after 5s" in message


def test_api_error_without_hint_is_unchanged():
    message = str(ApiError(500, "boom"))
    assert message == "HTTP 500: boom"


def test_create_temp_password_sends_string_expire_time(httpx2_mock):
    route = httpx2_mock.post("http://api.proxyrack.net/v1-beta/passwords").respond(
        json={
            "id": "PiAJYwAIg",
            "label": "temp password",
            "password": "temp-b65c8f",
            "expiration": {"time": "2024-03-11T14:09Z", "seconds": 299},
        }
    )
    with make_client() as client:
        created = client.create_temp_password("temp password", ttl_seconds=300)
    assert created.password == "temp-b65c8f"
    body = json.loads(route.calls.last.request.read())
    assert body == {"label": "temp password", "expireTime": "300"}


def test_list_temp_passwords(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/passwords").respond(
        json=[{"id": "ekgDFh1Ig", "label": "password1"}]
    )
    with make_client() as client:
        passwords = client.list_temp_passwords()
    assert passwords[0].id == "ekgDFh1Ig"


def test_active_connections(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/active-conns").respond(
        json=[
            {
                "createTime": "2024-03-19T14:35:50Z",
                "sourceAddr": "127.0.0.1:0",
                "destAddr": "api.proxyrack.net:80",
            }
        ]
    )
    with make_client() as client:
        connections = client.list_active_connections()
    assert connections[0].dest_addr == "api.proxyrack.net:80"


def test_stats(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/stats").respond(
        json={"release": {"count": 0, "limit": 70}}
    )
    with make_client() as client:
        stats = client.stats()
    assert stats.release is not None
    assert stats.release.limit == 70


def test_stats_rejects_non_dict_reply(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/stats").respond(json=[1, 2])
    with make_client() as client, pytest.raises(ProxyrackError) as exc_info:
        client.stats()
    assert "unexpected API reply" in str(exc_info.value)
    assert exc_info.value.raw == [1, 2]


def test_list_countries(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/countries").respond(json=["US", "FR", "DE"])
    with make_client() as client:
        raw = client.list_countries()
    assert raw == ["US", "FR", "DE"]


def test_list_country_cities(httpx2_mock):
    route = httpx2_mock.get("http://api.proxyrack.net/countries/US/cities").respond(
        json=["Dallas", "Chicago"]
    )
    with make_client() as client:
        raw = client.list_country_cities("US")
    assert raw == ["Dallas", "Chicago"]
    assert route.calls.last.request.url.path == "/countries/US/cities"


def test_list_country_isps(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/countries/US/isps").respond(json=["NTT America"])
    with make_client() as client:
        raw = client.list_country_isps("US")
    assert raw == ["NTT America"]


def test_list_countries_with_count(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/countries?includeCount=true").respond(
        json={"US": {"proxyCount": 13889}}
    )
    with make_client() as client:
        raw = client.list_countries(include_count=True)
    assert raw == {"US": {"proxyCount": 13889}}


def test_list_country_cities_with_count(httpx2_mock):
    route = httpx2_mock.get(
        "http://api.proxyrack.net/v1-beta/countries/US/cities?includeCount=true"
    ).respond(json={"New York": {"proxyCount": 7936}})
    with make_client() as client:
        raw = client.list_country_cities("US", include_count=True)
    assert raw == {"New York": {"proxyCount": 7936}}
    assert route.calls.last.request.url.params["includeCount"] == "true"


def test_list_country_isps_with_count(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/v1-beta/countries/US/isps?includeCount=true").respond(
        json={"NTT America": {"proxyCount": 162}}
    )
    with make_client() as client:
        raw = client.list_country_isps("US", include_count=True)
    assert raw == {"NTT America": {"proxyCount": 162}}


def test_country_ip_count(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/countries/US/count").respond(text="13889")
    with make_client() as client:
        value = client.country_ip_count("US")
    assert value == 13889


def test_geo_list_rejects_non_list_reply(httpx2_mock):
    httpx2_mock.get("http://api.proxyrack.net/countries/US/cities").respond(
        json={"error": "bad gateway"}
    )
    with make_client() as client, pytest.raises(ProxyrackError) as exc_info:
        client.list_country_cities("US")
    assert "unexpected API reply" in str(exc_info.value)
    assert exc_info.value.raw == {"error": "bad gateway"}


def test_geo_counts_reject_non_dict_reply(httpx2_mock):
    httpx2_mock.get(
        "http://api.proxyrack.net/v1-beta/countries/US/cities?includeCount=true"
    ).respond(json=["Dallas", "Chicago"])
    with make_client() as client, pytest.raises(ProxyrackError):
        client.list_country_cities("US", include_count=True)
