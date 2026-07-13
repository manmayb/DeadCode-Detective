# Reporters

> Turning a `ScanResult` into terminal, JSON, Markdown, HTML, or GitHub output.

**Package:** [`deadcode/reporters/`](../deadcode/reporters/)

## Dispatch

`write_report(result, fmt, path=None)` selects a renderer by `fmt`
(`json` / `markdown` / `html` / `github` / anything else → `terminal`) and optionally writes
to `path`. The terminal renderer additionally prints via `rich`.

```mermaid
flowchart LR
    RS[ScanResult] --> D{fmt}
    D -->|terminal| T[render_terminal]
    D -->|json| J[render_json]
    D -->|markdown| M[render_markdown]
    D -->|html| H[render_html]
    D -->|github| G[render_github]
```

All non-terminal renderers are **pure functions** `ScanResult -> str`, which makes them easy to
test and safe to call anywhere.

## Terminal (`terminal.py`)

Default output. Uses `rich` panels/tables. Shows the stats block, health/risk/cleanup, and
findings grouped by kind. Non-verbose mode caps each group at **15** items with a
"… and N more" hint; `--verbose` shows everything plus reasons. `KIND_LABELS` is the canonical
human label map reused by the Markdown/HTML/GitHub renderers.

## JSON (`json_reporter.py`)

`render_json` returns pretty-printed JSON (indent 2, trailing newline). This is the contract
the [VS Code extension](vscode-extension.md) and any scripting consumer rely on.

### Schema

```json
{
  "repository": "/abs/path/to/repo",
  "risk_score": "LOW",
  "health": { "score": 94, "grade": "A", "label": "Excellent", "summary": "..." },
  "estimated_cleanup_minutes": 5,
  "plugins_run": ["python", "react", "assets", "env"],
  "stats": {
    "unused_python_files": 0,
    "unused_react_components": 0,
    "unused_js_files": 0,
    "unused_images": 0,
    "unused_functions": 0,
    "unused_classes": 0,
    "unused_fastapi_routes": 0,
    "unused_env_variables": 0,
    "duplicate_env_variables": 0,
    "unused_sql_files": 0,
    "unused_config_files": 0,
    "potential_loc_removed": 0
  },
  "findings": [
    {
      "kind": "unused_python_file",
      "name": "app/old_helper.py",
      "path": "app/old_helper.py",
      "line": null,
      "reason": "No module imports found.",
      "plugin": "python",
      "meta": {}
    }
  ]
}
```

A runnable sample: [`examples/sample-reports/report.json`](../examples/sample-reports/report.json).

## Markdown (`markdown.py`)

`render_markdown` produces a headed document: metadata, a summary table of all counts, then
findings grouped by kind with reasons. Good for archiving or pasting into issues. Sample:
[`examples/sample-reports/report.md`](../examples/sample-reports/report.md).

## HTML (`html.py`)

`render_html` returns a single self-contained dark-themed HTML page (inline CSS, no external
assets). Suitable for CI artifacts. Note: the default `.gitignore` ignores `*.html`, so write
reports outside version control or adjust ignores.

## GitHub (`github.py`)

`render_github` is Markdown tuned for Actions:

- Leads with the sticky-comment marker `<!-- deadcode-detective-report -->`.
- Summary table + collapsible `<details>` per finding kind (capped at 50 per kind).
- Emits `::warning file=…,line=…::message` **workflow annotations** so findings appear inline
  on the PR "Files changed" view. The composite action greps these to count findings.

See [github-action.md](github-action.md) for how the action consumes this output.

## Adding a reporter

1. Create `reporters/<name>.py` with `render_<name>(result: ScanResult) -> str`.
2. Wire it into `write_report` in `reporters/__init__.py` (and `__all__` if public).
3. Reuse `KIND_LABELS` from `terminal.py` for consistent naming.
4. Add a test asserting on a `Scanner(fixture).scan()` result.
