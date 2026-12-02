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

Before pushing, run the CI mirror: `uv run prek run --group ci --all-files` — the same hooks `.github/workflows/checks.yaml` runs. Git hooks (prek) run ruff and file checks on commit, `ty` + `pytest` on push, commitizen on commit messages; install them once with `uv run prek install`.
