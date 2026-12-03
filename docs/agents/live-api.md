# Live API probing

How to probe the live Proxyrack API from an agent session without leaking credentials.

## Credential safety

- The `proxy-url` command prints the full proxy URL, username and API key included, and its output lands in the session chat. Do not run it in an agent session; the user can run it themselves when they want to see it.
- For probes, build the client directly from the stored profile instead:

  ```python
  from proxyrack.config import load_settings, resolve_credentials, resolve_profile

  profile = resolve_profile("NAME", load_settings())  # your profile name; None = default profile
  username, api_key = resolve_credentials(profile)
  ```

- Never echo `username` or `api_key` into chat output, files, or commit messages; redact them if a reply ever contains them.
- Credentials may also come from the `PROXYRACK_USERNAME` / `PROXYRACK_API_KEY` env vars, which override the profile.

## Selecting the profile

- `--profile` is a root-level option: it must precede the subcommand (`proxyrack --profile NAME sessions list`).
- `networks list` accepts no `--profile` flag; select the profile through the environment instead: `$env:PROXYRACK_PROFILE = "NAME"; uv run proxyrack networks list`.

## Probe recipes

All Proxy-Control requests travel through the proxy tunnel itself (`username;apikey@host:port`) — see `src/proxyrack/proxy_control.py`. Domain terms (binding, session, network) are defined in `GLOSSARY.md`; use them as written there.

- **Tunnel client**: `httpx2.Client(proxy=build_proxy_url(username, api_key, host, port))`. For a named session, append `;session=NAME` to the username first.
- **Bindings form only on real traffic.** Control requests to api.proxyrack.net never create one, so send `GET https://example.com` through the tunnel before expecting `stats` to be populated.
- **`stats` describes the serving binding**: the tunnel's port plus the `;session=` in the username select it. Empty `ipinfo`/`requestParams` is a normal no-live-binding-yet state, not an error.
- **`stats` and session details describe one session in two shapes**: `interval` in stats is the session's remaining lifetime — `interval.timestamp` (unix) equals `expireTime` (ISO) exactly, and `interval.seconds` counts down to it; `ipinfo` mirrors `proxy` (`ipinfo.proxyId` == `proxy.id`; `proxy` adds `timezone`, `ipinfo` adds `fingerprint`). Their `requestParams` differ in shape (stats: `refreshSeconds`/`timeoutSeconds` as ints; sessions: `ttl`/`timeout` as strings) and can disagree on `autoReplace`; `ttl` and `refreshSeconds` are the same knob.
- **Session ids** in `/v1-beta/sessions` are `{port}-{name}` for named sessions and the bare port number for unnamed ones. `GET /sessions/{id}` accepts numeric ids only, so resolve a session name through the list (this is what `sessions show` does).
- **Probe hygiene**: use disposable session names — they expire on their own TTL. `/release` is rate-limited per account, so probe releases sparingly.
