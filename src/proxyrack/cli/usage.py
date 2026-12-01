import json
from datetime import UTC, datetime

import typer

from proxyrack.cli._options import (
    ApiKeyOption,
    JsonOption,
    NetworkOption,
    ProxyOption,
    UsernameOption,
    make_proxy_control_client,
)
from proxyrack.cli.output import console, print_json, print_raw, print_table
from proxyrack.models import AccountStats

app = typer.Typer(help="Usage stats (Proxy-Control API)", no_args_is_help=True)


def _human_bytes(value: int) -> str:
    size = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1000 or unit == "TB":
            return f"{int(size)} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1000
    return f"{size:.1f} TB"


def _format_bytes(value: int | None) -> str | None:
    return None if value is None else f"{_human_bytes(value)} ({value})"


def _format_timestamp(value: int | None) -> str | None:
    if value is None:
        return None
    moment = datetime.fromtimestamp(value, tz=UTC).astimezone()
    return moment.strftime("%Y-%m-%d %H:%M:%S %Z")


def _stats_rows(stats: AccountStats) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    if stats.concurrent is not None:
        limit = f" / {stats.thread_limit}" if stats.thread_limit is not None else ""
        rows.append(("Concurrent threads", f"{stats.concurrent}{limit}"))
    if stats.thread_limit is not None:
        rows.append(("Thread limit", str(stats.thread_limit)))
    if stats.release is not None:
        rows.append(("Releases used", str(stats.release.count)))
        if stats.release.limit is not None:
            rows.append(("Releases limit", str(stats.release.limit)))
    if stats.interval is not None:
        rows.append(("Stats interval (seconds)", str(stats.interval.seconds)))
        reset = _format_timestamp(stats.interval.timestamp)
        if reset:
            rows.append(("Interval timestamp", reset))
    if stats.sticky_port_limit is not None:
        rows.append(("Sticky port limit", str(stats.sticky_port_limit)))
    if stats.dedicated_port_limit is not None:
        rows.append(("Dedicated port limit", str(stats.dedicated_port_limit)))
    if stats.bandwidth is not None:
        used = _format_bytes(stats.bandwidth.usage)
        if used:
            rows.append(("Bandwidth used", used))
        allowed = _format_bytes(stats.bandwidth.allowed)
        if allowed:
            rows.append(("Bandwidth allowed", allowed))
    if stats.transfer_gb is not None:
        used = _format_bytes(stats.transfer_gb.bytes_used)
        allowed = _format_bytes(stats.transfer_gb.bytes_allowed)
        if used:
            rows.append(("Transfer used", used))
        if allowed:
            rows.append(("Transfer allowed", allowed))
        if stats.transfer_gb.usage or stats.transfer_gb.limit:
            rows.append(
                ("Transfer usage / limit", f"{stats.transfer_gb.usage} / {stats.transfer_gb.limit}")
            )
    info = stats.ipinfo
    if info and info.ip:
        bits = [info.ip]
        location = ", ".join(part for part in (info.country, info.city) if part)
        if location:
            bits.append(location)
        if info.isp:
            bits.append(info.isp)
        if info.fingerprint and info.fingerprint.os_name:
            bits.append(info.fingerprint.os_name)
        if info.online is not None:
            bits.append("online" if info.online else "offline")
        rows.append(("Exit IP", "; ".join(bits)))
    if stats.request_params:
        rows.append(("Request params", json.dumps(stats.request_params, sort_keys=True)))
    return rows


@app.command("concurrent")
def concurrent_cmd(
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Show the current concurrent-usage count."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        value = client.concurrent()
    if json_output:
        print_json(value)
        return
    print_raw(value)


@app.command("stats")
def stats_cmd(
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Show account usage stats."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        raw = client.stats()
    if json_output:
        print_json(raw)
        return
    stats = AccountStats.model_validate(raw)
    if stats.release is None:
        print_raw("no recognizable stats in response; try --json for the full payload")
        return
    rows = _stats_rows(stats)
    print_table(
        "Account stats",
        [("Key", lambda row: row[0]), ("Value", lambda row: row[1])],
        rows,
    )
    console.print("[dim]full payload: add --json[/dim]")
