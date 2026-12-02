"""Composer for ready-to-use Proxyrack proxy URLs.

Parameters travel inside the username using the semicolon syntax:
``username;session=s1;country=us:password@host:port``
"""

import re
from dataclasses import dataclass, field
from urllib.parse import quote

from proxyrack.errors import ProxyrackError

AUTO_REPLACE_MODES = ("loose", "strict", "any", "none")
GEO_DB_NAMES = ("maxmind", "ipinfo")
OS_NAMES = ("Windows", "Linux", "Mac OS X", "FreeBSD")
URL_FORMATS = ("url", "userinfo", "host-port-user-pass", "host-port")
UPTIME_PATTERN = re.compile(r"^\d+[smhd]$")


@dataclass
class ProxyUrlOptions:
    session: str | None = None
    refresh_seconds: int | None = None
    refresh_minutes: int | None = None
    country: str | None = None
    city: str | None = None
    isp: str | None = None
    geo_db: str | None = None
    proxy_id: str | None = None
    proxy_ip: str | None = None
    auto_replace: str | None = None
    timeout_seconds: int | None = None
    os_name: str | None = None
    udp: bool = False
    proxy_uptime: str | None = None
    extra_params: list[str] = field(default_factory=list)

    def params(self) -> list[str]:
        if self.auto_replace is not None and self.auto_replace not in AUTO_REPLACE_MODES:
            raise ProxyrackError(
                f"invalid auto-replace mode {self.auto_replace!r}; "
                f"valid modes: {', '.join(AUTO_REPLACE_MODES)}"
            )
        if self.os_name is not None and self.os_name not in OS_NAMES:
            raise ProxyrackError(
                f"invalid OS name {self.os_name!r}; valid names: {', '.join(OS_NAMES)}"
            )
        if self.geo_db is not None and self.geo_db not in GEO_DB_NAMES:
            raise ProxyrackError(
                f"invalid geolocation database {self.geo_db!r}; "
                f"valid names: {', '.join(GEO_DB_NAMES)}"
            )
        if self.proxy_uptime is not None and not UPTIME_PATTERN.match(self.proxy_uptime):
            raise ProxyrackError(
                f"invalid proxy uptime {self.proxy_uptime!r}; "
                "expected <number><s|m|h|d>, e.g. 30m or 1d"
            )
        if self.proxy_id is not None and self.proxy_ip is not None:
            raise ProxyrackError("use either --proxy-id or --proxy-ip, not both")
        params: list[str] = []
        for key, value in (
            ("session", self.session),
            ("refreshSeconds", self.refresh_seconds),
            ("refreshMinutes", self.refresh_minutes),
            ("country", self.country),
            ("city", self.city),
            ("isp", self.isp),
            ("geoDb", self.geo_db),
            ("proxyId", self.proxy_id),
            ("proxyIp", self.proxy_ip),
            ("autoReplace", self.auto_replace),
            ("timeoutSeconds", self.timeout_seconds),
            ("osName", self.os_name),
            ("proxyUptime", self.proxy_uptime),
        ):
            if value is not None:
                params.append(f"{key}={value}")
        if self.udp:
            params.append("udp=true")
        for extra in self.extra_params:
            if "=" not in extra:
                raise ProxyrackError(f"invalid --param {extra!r}; expected key=value")
            params.append(extra)
        return params


def compose_proxy_url(
    username: str,
    password: str,
    host: str,
    port: int,
    options: ProxyUrlOptions,
    *,
    fmt: str = "url",
) -> str:
    if fmt not in URL_FORMATS:
        raise ProxyrackError(f"invalid format {fmt!r}; valid formats: {', '.join(URL_FORMATS)}")
    params = options.params()
    suffix = f";{';'.join(params)}" if params else ""
    userinfo = f"{quote(f'{username}{suffix}', safe=';=')}:{quote(password, safe='')}"
    hostport = f"{host}:{port}"
    if fmt == "url":
        return f"{userinfo}@{hostport}"
    if fmt == "userinfo":
        return userinfo
    if fmt == "host-port-user-pass":
        return f"{hostport}:{userinfo}"
    return hostport
