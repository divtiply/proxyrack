from typing import Annotated

import typer

from proxyrack.cli._options import (
    NetworkOption,
    current_profile,
)
from proxyrack.cli.output import print_raw
from proxyrack.config import load_settings, resolve_credentials, resolve_network
from proxyrack.proxy_url import URL_FORMATS, ProxyUrlOptions, compose_proxy_url


def proxy_url(
    network: NetworkOption = None,
    port: Annotated[
        int | None, typer.Option("--port", help="Override the network's default port")
    ] = None,
    session: Annotated[
        str | None,
        typer.Option("--session", help="Session name for multiple sessions on a sticky port"),
    ] = None,
    refresh_seconds: Annotated[
        int | None,
        typer.Option("--refresh-seconds", help="Sticky rotation interval in seconds (min 180)"),
    ] = None,
    refresh_minutes: Annotated[
        int | None, typer.Option("--refresh-minutes", help="Sticky rotation interval in minutes")
    ] = None,
    country: Annotated[str | None, typer.Option("--country", help="Country code, e.g. us")] = None,
    city: Annotated[str | None, typer.Option("--city", help="City name")] = None,
    isp: Annotated[str | None, typer.Option("--isp", help="ISP name")] = None,
    geo_db: Annotated[
        str | None,
        typer.Option("--geo-db", help="Geolocation database: maxmind (default) | ipinfo"),
    ] = None,
    proxy_id: Annotated[
        str | None,
        typer.Option(
            "--proxy-id", help="Proxy ID pinning a specific exit (see `proxyrack usage stats`)"
        ),
    ] = None,
    proxy_ip: Annotated[
        str | None,
        typer.Option(
            "--proxy-ip", help="Exit IP pinning a specific proxy (see `proxyrack usage stats`)"
        ),
    ] = None,
    auto_replace: Annotated[
        str | None, typer.Option("--auto-replace", help="loose | strict | any | none")
    ] = None,
    timeout_seconds: Annotated[
        int | None, typer.Option("--timeout-seconds", help="Connection timeout in seconds")
    ] = None,
    os_name: Annotated[
        str | None, typer.Option("--os-name", help="Windows | Linux | 'Mac OS X' | FreeBSD")
    ] = None,
    udp: Annotated[bool, typer.Option("--udp", help="Target UDP-enabled IPs only")] = False,
    proxy_uptime: Annotated[
        str | None,
        typer.Option("--proxy-uptime", help="Minimum proxy uptime, e.g. 30s, 30m, 12h, 1d"),
    ] = None,
    param: Annotated[
        list[str] | None,
        typer.Option("--param", help="Extra username parameter, key=value (repeatable)"),
    ] = None,
    fmt: Annotated[
        str, typer.Option("--format", help=f"Output format: {', '.join(URL_FORMATS)}")
    ] = "url",
) -> None:
    """Compose a ready-to-use proxy URL (local only, no API call)."""
    settings = load_settings()
    profile = current_profile(settings)
    host, base_port = resolve_network(network, profile)
    effective_port = port if port is not None else base_port
    options = ProxyUrlOptions(
        session=session,
        refresh_seconds=refresh_seconds,
        refresh_minutes=refresh_minutes,
        country=country,
        city=city,
        isp=isp,
        geo_db=geo_db,
        proxy_id=proxy_id,
        proxy_ip=proxy_ip,
        auto_replace=auto_replace,
        timeout_seconds=timeout_seconds,
        os_name=os_name,
        udp=udp,
        proxy_uptime=proxy_uptime,
        extra_params=list(param or []),
    )
    options.params()  # validate before touching credentials
    resolved_username, resolved_api_key = "", ""
    if fmt != "host-port":
        resolved_username, resolved_api_key = resolve_credentials(profile)
    result = compose_proxy_url(
        resolved_username,
        resolved_api_key,
        host,
        effective_port,
        options,
        fmt=fmt,
    )
    print_raw(result)
