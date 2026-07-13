# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project adheres to [Semantic Versioning](https://semver.org/). While in `0.x` (Alpha), minor
versions may include breaking changes — see
[docs/release-process.md](docs/release-process.md#versioning).

## [Unreleased]

### Added

- Comprehensive documentation system under [`docs/`](docs/): architecture, detection engine,
  plugin system, parser design, scanner, caching, configuration, CLI reference, reporters,
  GitHub Action, VS Code extension, health score, auto-fix, performance, limitations, roadmap,
  contributing, development, testing, release process, and FAQ.
- Architecture Decision Records in [`docs/adr/`](docs/adr/).
- Root community health files: `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`,
  `SUPPORT.md`, `ROADMAP.md`, and this `CHANGELOG.md`.
- GitHub issue/PR/discussion templates under `.github/`.
- [`examples/`](examples/) with sample configs, a workflow, and sample reports.
- Google-style docstrings and intent-focused comments across the Python package.

### Changed

- Documentation is now the single source of truth; `README.md` links into `docs/`.

> Documentation-only and comment-only changes in this section do not affect runtime behavior.

## [0.4.0]

Baseline release documented by this changelog. Highlights of the 0.4 surface:

### Added

- Python detection: unused files, functions, classes, and dead FastAPI routes (stdlib `ast`).
- React/JS/TS detection via a dependency-free regex parser, including `package.json`
  entry-point awareness.
- Assets detection: unused images, SQL files, and orphaned JSON/YAML configs.
- Env detection: unused and duplicate environment variables.
- Repository **Health Score** (0–100 + letter grade) and a coarse risk band.
- Safe `--fix` that deletes whole unused files only.
- Reporters: terminal, JSON, Markdown, HTML, and GitHub (with `::warning` annotations).
- Composite GitHub Action with sticky PR comments; VS Code diagnostics extension.
- Incremental, **content-based** cache fingerprint (stable across CI checkouts when
  `.deadcode_cache/` is persisted).
- Python reference counting includes default-argument, annotation, and return expressions
  (fixes false positives on callbacks such as Typer's `callback=`).

[Unreleased]: https://github.com/manmayb/DeadCode-Detective/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/manmayb/DeadCode-Detective/releases/tag/v0.4.0
