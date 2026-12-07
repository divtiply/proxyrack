# proxyrack

API wrapper and CLI client for the [Proxyrack](https://proxyrack.com) proxy service.

Covers both documented API surfaces:

- **Proxy-Control API** - commands sent through the proxy tunnel itself (`api.proxyrack.net`): sticky sessions, releases, active connections, thread usage, stats, temporary passwords.
- **Account API** - direct HTTPS calls to `app.proxyrack.com`: sub-users and shared access.

Geo-targeting inventory (through the **Proxy-Control API**):

- `proxyrack geo countries` - country codes available in the pool.
- `proxyrack geo cities US` - cities available in a country.
- `proxyrack geo isps US` - ISPs available in a country.
- `proxyrack geo count US` - number of available IPs in a country.

List commands accept `--counts` to include the number of currently available IPs per item (e.g. `proxyrack geo cities US --counts`).

Plus local helpers for day-to-day use:

- `proxyrack proxy-url` - compose ready-to-use proxy URLs with geo-targeting, TTL, session, auto-replace and other parameters. Ports: 10000+ are sticky ports; 9000 is the random port on networks that offer it (one HTTP Keep-Alive connection keeps one exit IP there).
- `proxyrack networks list` - the built-in registry of proxy networks, probed live for availability (needs credentials; without them the registry is shown unchecked).
- `proxyrack config` - layered configuration (flags -> environment -> config file).

## Installation

Requires Python >= 3.12 and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/divtiply/proxyrack
cd proxyrack
uv sync
uv run proxyrack --help
```

## Configuration

Credentials are stored as **profiles** — saved sets of `username` + `api-key` (+ optional default network) for any number of Proxyrack accounts.

```sh
proxyrack profile add main                # asks for username, api-key (hidden)
proxyrack profile add work --username <u> --api-key <k> --default-network mobile
proxyrack profile add main --default-network premium --force
                                          # change the default network; omitted values
                                          # (username, api-key, network) keep stored ones
proxyrack profile use main                # set the default profile
proxyrack profile list                    # names, masked keys, default marker
proxyrack profile remove work --yes
```

Profile selection order: `--profile NAME` flag → `PROXYRACK_PROFILE` env var → `default_profile` in the config file → the only profile when exactly one exists. Credentials resolve: `PROXYRACK_USERNAME`/`PROXYRACK_API_KEY` env vars → the selected profile (env wins over the profile, so CI scripts can inject credentials on top).

Per-account settings live in the profile (`default_network`); global settings in `proxyrack config` (`timeout`). Config file path: `proxyrack config path` (TOML; override the directory with `PROXYRACK_CONFIG_DIR`).

```toml
default_profile = "main"
timeout = 30.0

[profiles.main]
username = "..."
api_key = "..."
default_network = "unmetered"
```

## Usage

### Proxy-Control API (through the proxy)

```sh
proxyrack networks list
# Naming a sticky session: commands that route traffic through it take --port/--session
# (stats, release); `sessions show` is a pure lookup and takes the port or name as an argument.
proxyrack sessions list --network unmetered
proxyrack sessions list --wide
proxyrack sessions show 10001    # sticky session info by port or session name
proxyrack sessions release --network unmetered --port 10001
proxyrack sessions release --network unmetered --port 10000 --session mgr
proxyrack sessions release --network unmetered --all
proxyrack connections list --network premium
proxyrack usage threads
proxyrack usage stats                          # Request params / Exit IP reflect the proxy serving this request
proxyrack usage stats --port 10001             # send the stats request through a specific sticky port
proxyrack usage stats --port 10000 --session mgr   # inspect a named session's own binding on that port
proxyrack geo countries
proxyrack geo cities US
proxyrack geo count US
proxyrack passwords list
proxyrack passwords create --label ci-job --ttl 300
proxyrack whitelist add --expire-time 86400    # whitelist your current IP
proxyrack whitelist add --ip 203.0.113.7 --label office --expire-time 2026-12-31T23:59:59Z
proxyrack whitelist list
proxyrack whitelist remove C5Ctf9gOR
```

### Account API (direct HTTPS)

```sh
proxyrack sub-users list
proxyrack sub-users create --email a@b.c --first-name A --last-name B --password pw
proxyrack sub-users update bob --email new@b.c
proxyrack sub-users access add bob --service-id s-... --units 5
proxyrack sub-users access remove bob --service-id s-...
proxyrack sub-users delete bob
```

### Composing proxy URLs

```sh
proxyrack proxy-url --network mobile --country us --session s1
# user;session=s1;country=us:<api-key>@mobile.residential.proxyrack.net:10000

# pin a known exit by Proxy ID or Exit IP (both are shown by `proxyrack usage stats`)
proxyrack proxy-url --network unmetered --proxy-id PD50KM5LD0
proxyrack proxy-url --network unmetered --proxy-ip 41.43.224.85

# multiple geo values are comma-separated (city names without spaces)
proxyrack proxy-url --network unmetered --country US,CA,FR
proxyrack proxy-url --network unmetered --country US --city LosAngeles,Denver --isp Verizon,Comcast

# a leading minus excludes a value (use the --flag=value form so the minus is not read as a flag)
proxyrack proxy-url --network unmetered --country=-US

# geo matching uses Maxmind by default; switch the geolocation database
proxyrack proxy-url --network unmetered --country US --geo-db ipinfo

proxyrack proxy-url --network unmetered --refresh-minutes 10 --auto-replace strict --format host-port-user-pass
```

List commands print human-readable tables by default; add `--json` for raw API output. `--verbose` logs each request's method and URL (never credentials). `proxyrack version` (same as `--version`) prints the CLI version without touching the API.

### API response codes

Proxyrack answers with plain HTTP codes plus its own ones (407, 460–467, 560–565). The CLI appends a short hint to any of them:

| Code | Meaning |
| ---- | ------- |
| 407  | Authentication error — use the API key as the proxy password and connect from an allowed IP |
| 460  | Geo-targeting is not enabled for the network |
| 461  | Sticky port limit reached for the subscription |
| 463  | Malformed request |
| 464  | Host not allowed |
| 465  | Port not allowed |
| 466  | Too many requests — thread limit exceeded |
| 467  | Hourly release limit exceeded (geo parameter changes count as releases) |
| 560  | Geo location not found |
| 561  | Proxy unreachable |
| 562  | Proxy not found |
| 563  | Service unavailable |
| 564  | Proxy not online |
| 565  | Proxy handshake failed |

## Library use

```python
from proxyrack import ProxyControlClient, AccountClient

with ProxyControlClient(username, api_key, "unmetered.residential.proxyrack.net", 10000) as client:
    sessions = client.list_sessions()
```

## Development

```sh
uv sync
uv run ruff check .
uv run ruff format .
uv run jscpd src tests --exit-code
uv run ty check src tests
uv run pytest
```

Commits follow [Conventional Commits](https://www.conventionalcommits.org) via [commitizen](https://commitizen-tools.github.io/commitizen/):

```sh
uv run cz commit   # interactive conventional commit helper
uv run cz check    # validate a commit message
uv run cz bump     # bump version (pyproject + uv.lock + package __version__, git tag) and update CHANGELOG.md
```

PR commit messages are linted in CI (`commit-lint` job). Before the first release, tag the current version so `cz bump` has a base: `git tag v0.1.0`. Run `cz bump` with `--yes` in scripts and agent shells: without a TTY it stops at its prompts (e.g. "Is this the first tag created?" until the first release tag exists).

### Releases

A **Package Release** is triggered by pushing a `v*` tag (create it with `cz bump`). The `publish` workflow runs the same checks as CI, verifies the tag matches the package version, builds distributions and publishes them to PyPI via [trusted publishing](https://docs.pypi.org/trusted-publishers/) (OIDC through the `pypi` environment — no `PYPI_TOKEN` secret), then creates a GitHub Release with the CHANGELOG section for that version.

One-time setup (repository owner): create the `pypi` GitHub environment restricted to `v*` tags, and register the trusted publisher on pypi.org — owner `divtiply`, repository `proxyrack`, workflow `publish.yaml`, environment `pypi`.

## License

MIT
