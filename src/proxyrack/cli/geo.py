from typing import Annotated

import typer

from proxyrack.cli._options import (
    JsonOption,
    NetworkOption,
    make_proxy_control_client,
    parse_api_shape,
)
from proxyrack.cli.output import print_json, print_raw, print_table

app = typer.Typer(
    help="Geo-targeting inventory: countries, cities, ISPs and IP counts (Proxy-Control API)",
    no_args_is_help=True,
)

CountsOption = Annotated[
    bool,
    typer.Option("--counts", help="Include the number of available IPs per item"),
]


def _print_string_list(items) -> None:
    print_raw("\n".join(str(item) for item in items))


def _print_counts(items) -> None:
    rows = [(name or "—", values.get("proxyCount")) for name, values in items.items()]
    print_table(
        "Available IPs",
        [("Name", lambda row: row[0]), ("IPs", lambda row: row[1])],
        rows,
    )


def _print_geo(raw, counts: bool) -> None:
    if counts:
        _print_counts(parse_api_shape(raw, dict))
    else:
        _print_string_list(parse_api_shape(raw, list))


@app.command("countries")
def countries_cmd(
    counts: CountsOption = False,
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """List country codes available for geo-targeting."""
    with make_proxy_control_client(network) as client:
        raw = client.list_countries(include_count=counts)
    if json_output:
        print_json(raw)
        return
    _print_geo(raw, counts)


@app.command("cities")
def cities_cmd(
    country: str = typer.Argument(help="Country code, e.g. US"),
    counts: CountsOption = False,
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """List cities available in a country for geo-targeting."""
    with make_proxy_control_client(network) as client:
        raw = client.list_country_cities(country, include_count=counts)
    if json_output:
        print_json(raw)
        return
    _print_geo(raw, counts)


@app.command("isps")
def isps_cmd(
    country: str = typer.Argument(help="Country code, e.g. US"),
    counts: CountsOption = False,
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """List ISPs available in a country for geo-targeting."""
    with make_proxy_control_client(network) as client:
        raw = client.list_country_isps(country, include_count=counts)
    if json_output:
        print_json(raw)
        return
    _print_geo(raw, counts)


@app.command("count")
def count_cmd(
    country: str = typer.Argument(help="Country code, e.g. US"),
    network: NetworkOption = None,
    json_output: JsonOption = False,
) -> None:
    """Show the number of available IPs in a country."""
    with make_proxy_control_client(network) as client:
        value = client.country_ip_count(country)
    if json_output:
        print_json(value)
        return
    print_raw(value)
