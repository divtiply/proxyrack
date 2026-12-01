import typer

from proxyrack.cli._options import (
    ApiKeyOption,
    JsonOption,
    NetworkOption,
    ProxyOption,
    UsernameOption,
    make_proxy_control_client,
)
from proxyrack.cli.output import print_json, print_raw

app = typer.Typer(
    help="Geo-targeting inventory: countries, cities, ISPs and IP counts (Proxy-Control API)",
    no_args_is_help=True,
)


def _print_string_list(items) -> None:
    print_raw("\n".join(str(item) for item in items))


@app.command("countries")
def countries_cmd(
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """List country codes available for geo-targeting."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        raw = client.list_countries()
    if json_output:
        print_json(raw)
        return
    _print_string_list(raw)


@app.command("cities")
def cities_cmd(
    country: str = typer.Argument(help="Country code, e.g. US"),
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """List cities available in a country for geo-targeting."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        raw = client.list_country_cities(country)
    if json_output:
        print_json(raw)
        return
    _print_string_list(raw)


@app.command("isps")
def isps_cmd(
    country: str = typer.Argument(help="Country code, e.g. US"),
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """List ISPs available in a country for geo-targeting."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        raw = client.list_country_isps(country)
    if json_output:
        print_json(raw)
        return
    _print_string_list(raw)


@app.command("count")
def count_cmd(
    country: str = typer.Argument(help="Country code, e.g. US"),
    network: NetworkOption = None,
    proxy: ProxyOption = None,
    username: UsernameOption = None,
    api_key: ApiKeyOption = None,
    json_output: JsonOption = False,
) -> None:
    """Show the number of available IPs in a country."""
    with make_proxy_control_client(network, proxy, username, api_key) as client:
        value = client.country_ip_count(country)
    if json_output:
        print_json(value)
        return
    print_raw(value)
