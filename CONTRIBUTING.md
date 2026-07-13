# Contributing to DeadCode Detective

Thanks for your interest in contributing! This file is a short pointer; the full guide lives in
the documentation.

- **Start here:** [docs/contributing.md](docs/contributing.md)
- **Local setup & debugging:** [docs/development.md](docs/development.md)
- **Writing tests:** [docs/testing.md](docs/testing.md)
- **Cutting a release:** [docs/release-process.md](docs/release-process.md)
- **Design rationale (ADRs):** [docs/adr/](docs/adr/)

## TL;DR

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
deadcode scan --ignore tests/fixtures/   # self-scan should be clean
```

Then branch, make a focused change **with tests**, keep docs in sync, and open a PR using the
template. By participating you agree to our [Code of Conduct](CODE_OF_CONDUCT.md).

## Principles

- Keep runtime dependencies minimal ([ADR-0005](docs/adr/0005-minimal-dependencies.md)).
- Preserve the public API (CLI flags, JSON schema, `Plugin` contract) unless the PR is about
  changing it.
- If code and docs disagree, fix the docs to match the code.
