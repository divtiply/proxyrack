# Checks

One command mirrors CI: `uv run prek run --group ci --all-files` — the same hooks `.github/workflows/checks.yaml` runs. Run it before pushing.

Git hooks (prek) enforce the same list locally; install them once per clone with `uv run prek install`:

| Stage | Hooks |
| --- | --- |
| `pre-commit` | file hygiene (json/yaml/toml, end-of-file, trailing whitespace), `ruff check`, `ruff format --check` |
| `commit-msg` | commitizen (conventional commits) |
| `pre-push` | `jscpd` (copy/paste detector, zero tolerance on `src tests`), `ty check src tests`, `pytest` |

Tool versions are pinned by `uv.lock`: every check hook runs through `uv run`. CI selects hooks with `--group ci`; a new check hook must join that group or CI won't run it. Commit messages are also checked across a PR range by the `commit-lint` job in `ci.yaml`. Pushes to `main` are deliberately not re-checked remotely: the commit-msg hook is the enforcement point, and `git commit --no-verify` is an accepted escape hatch.
