# DeadCode Detective Documentation

**Version:** 0.4.0 (Alpha) · **Python:** ≥ 3.10 · **License:** [MIT](../LICENSE)

This directory is the **single source of truth** for DeadCode Detective. When a page here
conflicts with older notes elsewhere, trust these docs.

## Start here

| Audience | Read first |
|---|---|
| New users | [CLI reference](cli-reference.md) · [Configuration](configuration.md) |
| Contributors | [Contributing](contributing.md) · [Development](development.md) · [Testing](testing.md) |
| Reviewers / architects | [Architecture](architecture.md) · [ADRs](adr/) · [Limitations](limitations.md) |
| Integrators | [API reference](api.md) · [GitHub Action](github-action.md) · [Reporters](reporters.md) |

## Table of contents

### Product & architecture

1. [Architecture](architecture.md) — design, scan lifecycle, Mermaid diagrams
2. [Project structure](project-structure.md) — package layout and responsibilities
3. [Detection engine](detection-engine.md) — how findings are produced (all plugins)
4. [Plugin system](plugin-system.md) — contract, builtins, adding plugins
5. [Parser design](parser-design.md) — Python AST + JS/TS regex parsers
6. [Scanner](scanner.md) — orchestration, parallelism, finalization
7. [Caching](caching.md) — content fingerprint cache
8. [Health score](health-score.md) — 0–100 score and risk bands
9. [Auto-fix](auto-fix.md) — conservative whole-file deletion
10. [Performance](performance.md) — scaling, GIL, bottlenecks

### Surfaces

11. [Configuration](configuration.md) — `.deadcodeignore`, `pyproject.toml`, CLI flags
12. [CLI reference](cli-reference.md) — every option, exit code, examples
13. [Reporters](reporters.md) — terminal, JSON, Markdown, HTML, GitHub
14. [GitHub Action](github-action.md) — composite action and PR comments
15. [VS Code extension](vscode-extension.md) — diagnostics via CLI JSON

### API & extension

16. [API reference](api.md) — public classes, lifecycle, thread safety

### Process & quality

17. [Limitations](limitations.md) — false positives/negatives and non-goals
18. [Roadmap](roadmap.md) — planned work (not commitments)
19. [Contributing](contributing.md) — how to contribute
20. [Development](development.md) — local setup, debugging plugins/reporters/cache
21. [Testing](testing.md) — fixtures, suites, coverage
22. [Release process](release-process.md) — versioning and release checklist
23. [FAQ](faq.md) — common questions

### Design history

- [Architecture Decision Records](adr/) — context, decisions, trade-offs

### Assets

- [assets/](assets/) — architecture / pipeline / plugin-flow diagrams (SVG)

## Related root files

| File | Purpose |
|---|---|
| [README.md](../README.md) | Project landing page |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | Contributor pointer |
| [CHANGELOG.md](../CHANGELOG.md) | Release history |
| [ROADMAP.md](../ROADMAP.md) | High-level roadmap pointer |
| [SECURITY.md](../SECURITY.md) | Vulnerability reporting |
| [CODE_OF_CONDUCT.md](../CODE_OF_CONDUCT.md) | Community standards |
| [SUPPORT.md](../SUPPORT.md) | Where to get help |
| [examples/](../examples/) | Configs, workflows, sample reports |
| [PROJECT_SUMMARY.md](../PROJECT_SUMMARY.md) | Compact senior-review summary |

## Documentation principles

- Document **what exists**, not what we wish existed.
- Prefer explaining **why** a design exists over restating code.
- When code and docs disagree, **fix the docs** (unless the code is an obvious bug).
- Keep internal links current; avoid duplicating long explanations across pages.
