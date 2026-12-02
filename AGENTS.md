# proxyrack

## Agent skills

### Issue tracker

Issues live in GitHub Issues at `divtiply/proxyrack` (`gh` CLI). See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical triage labels are used as-is (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout: root `GLOSSARY.md` + `docs/adr/`. See `docs/agents/domain.md`.

### Live API probing

Probing the live Proxyrack API from an agent session: credential-safety rules and tunnel recipes. See `docs/agents/live-api.md`.

### Checks

One command mirrors CI: `uv run prek run --group ci --all-files`. Git hooks and the full check policy: see `docs/agents/checks.md`.
