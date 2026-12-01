# proxyrack-cli

API wrapper and CLI client for the [Proxyrack](https://proxyrack.com) proxy service.

Covers both documented API surfaces:

- **Proxy-Control API** - commands sent through the proxy tunnel itself (`api.proxyrack.net`): sticky sessions, releases, active connections, thread usage, stats, temporary passwords.
- **Account API** - direct HTTPS calls to `app.proxyrack.com`: sub-users and shared access.

Plus local helpers for day-to-day use:

- `proxyrack proxy-url` - compose ready-to-use proxy URLs with geo-targeting, TTL, session, auto-replace and other parameters.
- `proxyrack networks list` - the built-in registry of proxy networks.
- `proxyrack config` - layered configuration (flags -> environment -> config file).

## Installation

Requires Python >= 3.11 and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/divtiply/proxyrack-cli
cd proxyrack-cli
uv sync
uv run proxyrack --help
```

## Configuration

Credentials resolve in layers: CLI flags (`--username`, `--api-key`) -> environment (`PROXYRACK_USERNAME`, `PROXYRACK_API_KEY`) -> config file.

```sh
proxyrack config set username <username>
proxyrack config set api-key <api key>
proxyrack config set default-network unmetered   # optional
proxyrack config show
```

Config file path: `proxyrack config path` (TOML; override the directory with `PROXYRACK_CONFIG_DIR`).

## Usage

### Proxy-Control API (through the proxy)

```sh
proxyrack networks list
proxyrack sessions list --network unmetered
proxyrack sessions release --network unmetered --port 10001
proxyrack sessions release --network unmetered --all
proxyrack connections list --proxy premium.residential.proxyrack.net:10000
proxyrack usage concurrent
proxyrack usage stats
proxyrack passwords list
proxyrack passwords create --label ci-job --ttl 300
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
# user;session=s1;country=us:<api-key>@mobile.residential.proxyrack.net:9000

proxyrack proxy-url --network unmetered --refresh-minutes 10 --auto-replace strict --format host-port-user-pass
```

List commands print human-readable tables by default; add `--json` for raw API output. `--verbose` logs each request's method and URL (never credentials).

## Library use

```python
from proxyrack_cli import ProxyControlClient, AccountClient

with ProxyControlClient(username, api_key, "unmetered.residential.proxyrack.net", 10000) as client:
    sessions = client.list_sessions()
```

## Development

```sh
uv sync
uv run pytest
uv run ruff check .
uv run ruff format .
uv run ty check src tests
```

Commits follow [Conventional Commits](https://www.conventionalcommits.org) via [commitizen](https://commitizen-tools.github.io/commitizen/):

```sh
uv run cz commit   # interactive conventional commit helper
uv run cz check    # validate a commit message
uv run cz bump     # bump version (pyproject + git tag) and update CHANGELOG.md
```

PR commit messages are linted in CI (`commit-lint` job). Before the first release, tag the current version so `cz bump` has a base: `git tag v0.1.0`.

## License

MIT
