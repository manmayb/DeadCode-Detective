# Examples

Copy-paste-ready configuration, a CI workflow, and **real** sample reports.

## Contents

| Path | What it is |
|---|---|
| [`pyproject.toml`](pyproject.toml) | Example `[tool.deadcode-detective]` configuration |
| [`.deadcodeignore`](.deadcodeignore) | Example ignore file (gitignore-style) |
| [`workflows/deadcode.yml`](workflows/deadcode.yml) | Drop-in GitHub Action workflow (with cache) |
| [`workflows/ci-gate.yml`](workflows/ci-gate.yml) | Minimal "fail on findings" CI gate |
| [`sample-reports/report.json`](sample-reports/report.json) | Real `--json` output |
| [`sample-reports/report.md`](sample-reports/report.md) | Real `--markdown` output |
| [`sample-reports/report.html`](sample-reports/report.html) | Real `--html` output |
| [`sample-reports/github-report.md`](sample-reports/github-report.md) | Real `--github` output (with `::warning` annotations) |

## Example repository

The repository ships a realistic messy project at
[`tests/fixtures/sample_project/`](../tests/fixtures/sample_project/) — mixed Python/FastAPI,
React/TS, assets, and an `.env`. The sample reports here were produced by scanning it:

```bash
deadcode scan tests/fixtures/sample_project --json     > examples/sample-reports/report.json
deadcode scan tests/fixtures/sample_project --markdown > examples/sample-reports/report.md
deadcode scan tests/fixtures/sample_project --html     > examples/sample-reports/report.html
deadcode scan tests/fixtures/sample_project --github   > examples/sample-reports/github-report.md
```

> Absolute paths in the committed samples were replaced with `/path/to/sample_project` for
> portability. Re-running locally will show your real path.

## Using the config examples

Copy `pyproject.toml`'s `[tool.deadcode-detective]` table into your project's `pyproject.toml`,
or drop `.deadcodeignore` at your repo root. See [docs/configuration.md](../docs/configuration.md).

## Using the workflow

Copy `workflows/deadcode.yml` into your repo's `.github/workflows/`. It checks out the code,
restores the content-based cache, and runs the scan on pushes and PRs. See
[docs/github-action.md](../docs/github-action.md).
