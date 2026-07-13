# Architecture Decision Records

An ADR captures a significant design decision: its **context**, the **decision**, the
**alternatives** considered, the **consequences**, and the likely **future direction**.

We record ADRs so that the *why* behind the code survives contributor turnover, and so that
revisiting a decision later starts from the original reasoning rather than guesswork.

## Format

Each ADR uses the template in [`0000-template.md`](0000-template.md): Status, Context,
Decision, Alternatives, Consequences, Future direction.

## Status values

- **Accepted** — in force today.
- **Superseded** — replaced by a later ADR (linked).
- **Proposed** — under discussion.

## Index

| ADR | Title | Status |
|---|---|---|
| [0001](0001-python-ast-over-runtime-inspection.md) | Use the Python AST instead of runtime inspection | Accepted |
| [0002](0002-regex-js-parser.md) | Use a regex JS/TS parser in v0.x | Accepted |
| [0003](0003-plugin-architecture.md) | Plugin architecture with a fixed builtin order | Accepted |
| [0004](0004-conservative-auto-fix.md) | Conservative, whole-file-only auto-fix | Accepted |
| [0005](0005-minimal-dependencies.md) | Minimal runtime dependencies | Accepted |
| [0006](0006-repository-first-analysis.md) | Repository-first, breadth-over-depth analysis | Accepted |
