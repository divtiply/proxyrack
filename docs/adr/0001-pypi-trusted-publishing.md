# PyPI publishing via OIDC trusted publishing

Package Releases publish to PyPI from the `publish` workflow on `v*` tags, using a GitHub environment `pypi` with OIDC (`id-token: write`) instead of a `PYPI_TOKEN` secret. This removes any long-lived credential from the repo; the one-time cost is manual trusted-publisher registration on pypi.org (owner/repo/workflow/environment). Publishing is gated on the shared checks workflow, a tag-vs-version guard, and a deploy restriction to `v*` tags.

## Considered Options

- API token in `PYPI_TOKEN` secret: rejected — a long-lived secret to store and rotate.
- TestPyPI staging before every release: rejected — a second environment and second trusted-publisher registration for little value on a single-maintainer project.
