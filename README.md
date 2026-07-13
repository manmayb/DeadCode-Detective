# DeadCode Detective

> **Find code that nobody uses.**

DeadCode Detective is a fast, language-aware static analysis tool that identifies unused code across modern codebases. It is **not an AI tool**, **not a linter**, and **not a formatter**.

## Features (v0.4)

- Unused Python files, functions, and classes
- Dead FastAPI routes (unmounted routers)
- Unused React / JS / TS components and modules
- Unused images, SQL files, and orphaned JSON/YAML
- Unused and duplicate environment variables
- Ignore rules (`.deadcodeignore`, `pyproject.toml`, `--ignore`)
- Incremental caching and parallel plugin scanning
- Repository **Health Score** (0–100 + letter grade)
- Safe **`--fix`** (deletes whole unused files only)
- Terminal, JSON, Markdown, HTML, and GitHub Actions reports
- GitHub Action with **PR comments** and VS Code extension

## Install

```bash
pip install -e .
```

## Usage

```bash
deadcode scan
deadcode scan --verbose
deadcode scan --json
deadcode scan --github
deadcode scan --ignore tests/
deadcode scan --jobs 4
deadcode scan --dry-run          # preview safe file deletions
deadcode scan --fix --dry-run   # same
deadcode scan --fix             # delete unused files (after reviewing dry-run)
deadcode scan --no-fail
```

### Safe auto-fix

`--fix` only deletes **entire unused files** (Python/JS modules, components, images, SQL, configs). It never rewrites functions, classes, routes, or env files.

```bash
deadcode scan --fix --dry-run   # see what would go
deadcode scan --fix             # apply
```

### Ignore rules

`.deadcodeignore`:

```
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

## GitHub Action

```yaml
- uses: ./.github/actions/deadcode-detective
  with:
    path: "."
    args: "--ignore tests/"
    comment-on-pr: "true"
```

On pull requests, the action updates a single sticky comment marked with `<!-- deadcode-detective-report -->`.

## VS Code

See [vscode-extension/README.md](vscode-extension/README.md).

## Architecture

```
CLI → Scanner → Plugins → Health Score → Reporter
                ↘ Safe Fixer (optional)
```

For a full technical overview aimed at senior review, see [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md).

## Development

```bash
uv pip install -e ".[dev]"
pytest
```

## License

MIT
