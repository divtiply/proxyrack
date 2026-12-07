## v0.4.0 (2026-12-07)

### Feat

- require python >=3.12 and adopt modern ruff rule set

## v0.3.0 (2026-12-07)

### Feat

- **cli**: add version command

### Fix

- **cli**: make version test pass on linux arch

## v0.2.0 (2026-12-07)

### Feat

- **usage**: report session expiry and proxy ID in stats

### Fix

- **cli**: code-review fixes for output convention sweep
- **cli**: unify command output conventions across Proxy-Control commands
- **tests**: narrow optional models before attribute access

### Refactor

- **config**: move profile mutation invariants into ProfileStore (#10)
- **api**: drop stale --json hint from unexpected-reply error
- **api**: validate replies behind the wrapper seam

## v0.1.1 (2026-12-02)

## v0.1.0 (2026-12-02)

### Feat

- release a named sticky session with sessions release --session
- let usage stats select the port and named session it describes
- add --geo-db to select the geolocation database
- add --counts to geo list commands
- explain Proxyrack response codes in API errors
- add whitelist group for dynamic IP whitelisting
- add sessions show for single sticky session info
- pin proxy exits via --proxy-id and --proxy-ip
- probe network availability and group networks list
- show full session details behind sessions list --wide
- rename usage concurrent to threads and polish stats output
- add geo commands for countries, cities, ISPs and IP counts
- expand usage stats output with all /stats fields
- prompt for profile default network and reuse stored values on overwrite
- add credential profiles for multiple accounts
- add proxyrack API wrapper and CLI

### Fix

- **config**: restore owner-only mode on reused temp files
- **profile**: cancel profile add on Ctrl-C or EOF at the network prompt
- **cli**: skip non-dict items when resolving session names
- **config**: create the temp config owner-only before writing
- **cli**: fail cleanly on unexpected API reply shapes
- **config**: save config atomically with owner-only permissions
- order --wide help text columns to match the table
- show the session column in narrow sessions list
- resolve sessions show names through the sessions list
- keep raw credentials in proxy-url formats consumed by curl
- raise clean error on malformed config.toml
- guard non-JSON API replies in whitelist add and passwords create
- percent-encode credentials in composed proxy URLs
- unwrap sub-users list envelope

### Refactor

- reorder sessions columns from identity to metadata
- group top-level commands by API surface in help
- extract shared reply parsing and add passwords create test
- dedupe client setup, drop dead code and duplicate messages
- drop per-command username, api-key and proxy options
