# DeadCode Detective

> **Find code that nobody uses.**

[![CI](https://github.com/manmayb/DeadCode-Detective/actions/workflows/ci.yml/badge.svg)](https://github.com/manmayb/DeadCode-Detective/actions/workflows/ci.yml)
[![Self-scan](https://github.com/manmayb/DeadCode-Detective/actions/workflows/deadcode.yml/badge.svg)](https://github.com/manmayb/DeadCode-Detective/actions/workflows/deadcode.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-3db8a0.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%20|%203.11%20|%203.12%20|%203.13-blue.svg)](pyproject.toml)
[![Status: Alpha](https://img.shields.io/badge/status-alpha-orange.svg)](docs/roadmap.md)

DeadCode Detective is a fast, language-aware **static** analysis tool that identifies unused
code and assets across modern, polyglot repositories. It is **not an AI tool**, **not a
linter**, and **not a formatter**.

It finds unused Python modules/functions/classes, dead FastAPI routes, unused React/JS/TS
modules, orphaned images/SQL/configs, and unused/duplicate env keys — then scores the whole
repository with a **Health Score** and can safely delete whole unused files.

## Documentation

Full docs live in **[`docs/`](docs/)** (the single source of truth). Quick links:

- [Architecture](docs/architecture.md) · [Project structure](docs/project-structure.md) · [API reference](docs/api.md)
- [CLI reference](docs/cli-reference.md) · [Configuration](docs/configuration.md)
- [Detection engine](docs/detection-engine.md) · [Health score](docs/health-score.md) · [Auto-fix](docs/auto-fix.md)
- [GitHub Action](docs/github-action.md) · [VS Code extension](docs/vscode-extension.md)
- [Limitations](docs/limitations.md) · [Roadmap](docs/roadmap.md) · [ADRs](docs/adr/)
- [Contributing](docs/contributing.md) · [Development](docs/development.md) · [Testing](docs/testing.md)

## Features (v0.4)

- Unused Python files, functions, and classes
- Dead FastAPI routes (unmounted routers)
- Unused React / JS / TS components and modules
- Unused images, SQL files, and orphaned JSON/YAML
- Unused and duplicate environment variables
- Ignore rules (`.deadcodeignore`, `pyproject.toml`, `--ignore`)
- Incremental **content-based** caching and parallel plugin scanning
- Repository **Health Score** (0–100 + letter grade)
- Safe **`--fix`** (deletes whole unused files only)
- Terminal, JSON, Markdown, HTML, and GitHub Actions reports
- GitHub Action with **sticky PR comments** and a VS Code extension

## Install

```bash
pip install -e .
```

> Not yet published to PyPI — install from source for now. See [roadmap](docs/roadmap.md).

## Usage

```bash
deadcode scan                    # scan CWD (exits 1 if findings — CI gate)
deadcode scan --verbose          # show every finding + reason
deadcode scan --json             # machine-readable output
deadcode scan --github           # GitHub-flavored report + annotations
deadcode scan --ignore tests/    # ignore paths
deadcode scan --jobs 4           # parallel workers
deadcode scan --fix --dry-run    # preview safe file deletions
deadcode scan --fix              # delete unused files (after reviewing dry-run)
deadcode scan --no-fail          # never exit non-zero
```

Full flag list and exit codes: [docs/cli-reference.md](docs/cli-reference.md).

### Safe auto-fix

`--fix` only deletes **entire unused files** (Python/JS modules, components, images, SQL,
configs). It never rewrites functions, classes, routes, or env files, and refuses paths outside
the project root. Details: [docs/auto-fix.md](docs/auto-fix.md).

### Configuration

`.deadcodeignore`:

```text
tests/
migrations/
```

`pyproject.toml`:

```toml
[tool.deadcode-detective]
ignore = ["tests/", "migrations/"]
jobs = 4
cache = true
```

More: [docs/configuration.md](docs/configuration.md) and [`examples/`](examples/).

## GitHub Action

```yaml
- uses: ./.github/actions/deadcode-detective
  with:
    path: "."
    args: "--ignore tests/"
    comment-on-pr: "true"
```

On pull requests the action updates a single sticky comment marked
`<!-- deadcode-detective-report -->`. Details: [docs/github-action.md](docs/github-action.md).

## VS Code

Inline diagnostics powered by the CLI's JSON output. See
[docs/vscode-extension.md](docs/vscode-extension.md) and
[vscode-extension/README.md](vscode-extension/README.md).

## Architecture

```text
CLI → Scanner → Plugins (python → react → assets → env) → Health Score → Reporter
                     ↘ ScanCache (content fingerprint)   ↘ Safe Fixer (optional)
```

Deep dive: [docs/architecture.md](docs/architecture.md). For a compact senior-review overview,
see [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md).

## Supported platforms & versions

- **Python:** ≥ 3.10 (CI tests 3.10 and 3.12; classifiers cover 3.10–3.13).
- **OS:** Linux, macOS, Windows (pure Python, tiny dependencies: `typer`, `rich`, and `tomli`
  on 3.10).

## Non-goals

DeadCode Detective is intentionally not an AI/LLM product, linter, formatter, profiler, or type
checker. See [docs/limitations.md](docs/limitations.md#non-goals-by-design).

## Contributing

Issues and PRs welcome — start with [CONTRIBUTING.md](CONTRIBUTING.md) and
[docs/development.md](docs/development.md). Please follow the
[Code of Conduct](CODE_OF_CONDUCT.md).

## License

[MIT](LICENSE)
