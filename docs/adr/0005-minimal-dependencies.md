# ADR-0005: Minimal runtime dependencies

- **Status:** Accepted
- **Date:** 2026-01

## Context

The tool is meant to be trivial to install and fast to spin up in CI and pre-commit hooks. Heavy
dependency trees slow installs, invite version conflicts, and enlarge the security surface.

## Decision

Keep runtime dependencies tiny: **`typer`** (CLI) and **`rich`** (terminal UX), plus **`tomli`**
only on Python < 3.11 (stdlib `tomllib` on 3.11+). No tree-sitter, no LSP, no Node toolchain,
no network calls at scan time. Dev-only extras (`pytest`, `pytest-cov`) live under
`[project.optional-dependencies].dev`.

## Alternatives considered

- **Bundle a JS parser / TS compiler** — better JS accuracy, but a large (often native or
  Node) dependency. Rejected for the core; see [ADR-0002](0002-regex-js-parser.md).
- **Add a config/schema/validation library** — convenience, but stdlib `tomllib`/`tomli` and
  dataclasses suffice. Rejected as unnecessary.
- **Use a heavier CLI framework** — no benefit over Typer for our surface.

## Consequences

- **Fast, conflict-resistant installs**; easy to vendor into CI images.
- **Smaller security/audit surface.**
- **Accepted limitation:** some accuracy (notably JS/TS) is left on the table because we decline
  the dependencies that would provide it. Where that matters, we plan optional extras rather
  than core dependencies.

## Future direction

Offer accuracy-boosting parsers (TS compiler API, tree-sitter) as **optional** extras so the
default install stays minimal while power users can opt in. Tracked in
[roadmap.md](../roadmap.md).
