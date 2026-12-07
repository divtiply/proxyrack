# Checks

One command mirrors CI: `uv run prek run --group ci --all-files` — the same hooks `.github/workflows/checks.yaml` runs. Run it before pushing.

Git hooks (prek) enforce the same list locally; install them once per clone with `uv run prek install`:

| Stage | Hooks |
| --- | --- |
| `pre-commit` | file hygiene (json/yaml/toml, end-of-file, trailing whitespace), `ruff check`, `ruff format --check` |
| `commit-msg` | commitizen (conventional commits) |
| `pre-push` | `jscpd` (copy/paste detector, zero tolerance on `src tests`), `ty check src tests`, `pytest` |

When applying findings with `ruff check --fix`, re-read the file before the next edit: the fixer reorders import blocks, invalidating edit anchors from the previous read.

Tool versions are pinned by `uv.lock`: every check hook runs through `uv run`. CI selects hooks with `--group ci`; a new check hook must join that group or CI won't run it. Commit messages are also checked across a PR range by the `commit-lint` job in `ci.yaml`. Pushes to `main` are deliberately not re-checked remotely: the commit-msg hook is the enforcement point, and `git commit --no-verify` is an accepted escape hatch.

Multi-line commit messages from PowerShell go through a temp file: write the message as UTF-8 without BOM (`[IO.File]::WriteAllText($path, $msg, [Text.UTF8Encoding]::new($false))`) and commit with `git commit -F $path`, then delete the file. A here-string passed to `-m` arg-splits (git exits 129), and piping one into `git commit -F -` reaches commitizen with mangled encoding and fails the check.

Known environment quirk: in a linked worktree whose checkout sits on a different volume than the git dir (worktree on `C:`, repo on `D:`), the commit-msg stage fails with `Trivial strip failed` — prek can't materialize `COMMIT_EDITMSG` across volumes. Verify the message with `uv run cz check -m "<message>"`; if it passes, this is the quirk, not the message — commit with `--no-verify` (CI's `commit-lint` still checks messages across the PR range).
