"""Client for the Proxy-Control API.

Commands are sent through the proxy tunnel itself to api.proxyrack.net,
authenticated with the proxy credentials (username + API key).
"""

from typing import Any
from urllib.parse import quote

import httpx2

from proxyrack.base import BaseClient, validated, validated_list, validated_shape
from proxyrack.errors import ProxyrackError
from proxyrack.models import (
    AccountStats,
    ActiveConnection,
    StickySession,
    TemporaryPassword,
    TemporaryPasswordCreated,
    WhitelistedIp,
)

API_BASE = "http://api.proxyrack.net"


def _geo_url(path: str, include_count: bool) -> str:
    # Counts are only supported on the v1-beta geo endpoints.
    if include_count:
        return f"{API_BASE}/v1-beta{path}?includeCount=true"
    return f"{API_BASE}{path}"


def build_proxy_url(username: str, password: str, host: str, port: int) -> str:
    return f"http://{quote(username, safe='')}:{quote(password, safe='')}@{host}:{port}"


class ProxyControlClient(BaseClient):
    def __init__(
        self,
        username: str,
        password: str,
        host: str,
        port: int,
        *,
        timeout: float = 30.0,
        verbose: bool = False,
    ):
        self._username = username
        self._password = password
        self._host = host
        self._port = port
        super().__init__(timeout=timeout, verbose=verbose)

    @property
    def username(self) -> str:
        return self._username

    @property
    def port(self) -> int:
        return self._port

    def _build_client(self) -> httpx2.Client:
        proxy = build_proxy_url(self._username, self._password, self._host, self._port)
        return httpx2.Client(proxy=proxy)

    def list_sessions(self) -> list[StickySession]:
        return validated_list(self._request("GET", f"{API_BASE}/v1-beta/sessions"), StickySession)

    def session_info(self, session: str) -> StickySession:
        return validated(
            self._request("GET", f"{API_BASE}/v1-beta/sessions/{quote(session, safe='')}"),
            StickySession,
        )

    def release(self) -> Any:
        return self._request("GET", f"{API_BASE}/release")

    def release_all(self) -> Any:
        return self._request("GET", f"{API_BASE}/release_all")

    def list_active_connections(self) -> list[ActiveConnection]:
        return validated_list(
            self._request("GET", f"{API_BASE}/v1-beta/active-conns"), ActiveConnection
        )

    def concurrent(self) -> int:
        value = self._request("GET", f"{API_BASE}/concurrent")
        try:
            return int(str(value))
        except ValueError:
            raise ProxyrackError(f"unexpected /concurrent response: {value!r}") from None

    def list_countries(self, include_count: bool = False) -> list[Any] | dict[str, Any]:
        return self._geo_list(
            self._request("GET", _geo_url("/countries", include_count)), include_count
        )

    def list_country_cities(
        self, country: str, include_count: bool = False
    ) -> list[Any] | dict[str, Any]:
        reply = self._request(
            "GET",
            _geo_url(f"/countries/{quote(country, safe='')}/cities", include_count),
        )
        return self._geo_list(reply, include_count)

    def list_country_isps(
        self, country: str, include_count: bool = False
    ) -> list[Any] | dict[str, Any]:
        reply = self._request(
            "GET",
            _geo_url(f"/countries/{quote(country, safe='')}/isps", include_count),
        )
        return self._geo_list(reply, include_count)

    def _geo_list(self, raw: object, include_count: bool) -> list[Any] | dict[str, Any]:
        return validated_shape(raw, dict if include_count else list)

    def country_ip_count(self, country: str) -> int:
        value = self._request("GET", f"{API_BASE}/countries/{quote(country, safe='')}/count")
        try:
            return int(str(value))
        except ValueError:
            raise ProxyrackError(f"unexpected /count response: {value!r}") from None

    def stats(self) -> AccountStats:
        return validated(self._request("GET", f"{API_BASE}/stats"), AccountStats)

    def list_ip_whitelist(self) -> list[WhitelistedIp]:
        return validated_list(
            self._request("GET", f"{API_BASE}/v1-beta/ip-whitelist"), WhitelistedIp
        )

    def add_ip_whitelist(
        self, *, ip: str | None, label: str | None, expire_time: str
    ) -> WhitelistedIp:
        body: dict[str, str] = {"expireTime": expire_time}
        if ip is not None:
            body["ip"] = ip
        if label is not None:
            body["label"] = label
        return validated(
            self._request("POST", f"{API_BASE}/v1-beta/ip-whitelist", json=body), WhitelistedIp
        )

    def delete_ip_whitelist(self, entry_id: str) -> Any:
        return self._request(
            "DELETE", f"{API_BASE}/v1-beta/ip-whitelist/{quote(entry_id, safe='')}"
        )

    def create_temp_password(
        self, label: str, *, ttl_seconds: int | None = None, expire_at: int | None = None
    ) -> TemporaryPasswordCreated:
        value = ttl_seconds if ttl_seconds is not None else expire_at
        if value is None:
            raise ProxyrackError("either ttl_seconds or expire_at is required")
        return validated(
            self._request(
                "POST",
                f"{API_BASE}/v1-beta/passwords",
                json={"label": label, "expireTime": str(value)},
            ),
            TemporaryPasswordCreated,
        )

    def list_temp_passwords(self) -> list[TemporaryPassword]:
        return validated_list(
            self._request("GET", f"{API_BASE}/v1-beta/passwords"), TemporaryPassword
        )
