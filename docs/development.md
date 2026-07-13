# Development

> Local setup and day-to-day workflows, including debugging plugins, reporters, and the cache.

## Prerequisites

- Python **≥ 3.10** (CI tests 3.10 and 3.12).
- `git`. Node/VS Code only needed for the extension.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dev]"              # installs typer, rich, pytest, pytest-cov
```

This installs the `deadcode` console script in editable mode, so code edits take effect
immediately.

## Everyday commands

```bash
pytest -q                            # run the suite
pytest --cov=deadcode --cov-report=term-missing   # with coverage
deadcode scan --ignore tests/fixtures/            # self-scan
deadcode scan tests/fixtures/sample_project --verbose  # scan the fixture
```

## Project entry points for reading code

Start at [`architecture.md`](architecture.md), then follow a scan:
`cli/main.py` → `core/scanner.py` → `core/project.py` → `plugins/*` → `reporters/*`.

## Debugging a plugin

1. Point the CLI at the fixture and add `--verbose`:
   ```bash
   deadcode scan tests/fixtures/sample_project --verbose --no-cache
   ```
   Use `--no-cache` so you always re-run analysis while iterating.
2. To isolate a single plugin in a REPL/script:
   ```python
   from pathlib import Path
   from deadcode.core.project import Project
   from deadcode.plugins.python.plugin import PythonPlugin

   project = Project.discover(Path("tests/fixtures/sample_project"))
   for f in PythonPlugin().scan(project):
       print(f.kind.value, f.location, f.name, "-", f.reason)
   ```
3. For parser-level questions, inspect the model directly:
   ```python
   from pathlib import Path
   from deadcode.parsers.python_parser import parse_python_module

   src = Path("some_file.py").read_text()
   info = parse_python_module(Path("."), Path("some_file.py"), src)
   print(info.name_refs)     # why is a symbol considered used/unused?
   print(info.imports, info.is_entry_point)
   ```

Tips:
- If a symbol is wrongly reported unused, check whether its name is *loaded* anywhere
  (`name_refs`), and whether it should be in an allowlist ([detection-engine.md](detection-engine.md)).
- If a JS file is wrongly reported, check `resolve_js_import` handling of its specifier /
  alias ([parser-design.md](parser-design.md)).

## Debugging a reporter

Reporters are pure `ScanResult -> str` functions (except terminal, which also prints). Render
directly:

```python
from pathlib import Path
from deadcode.core.scanner import Scanner
from deadcode.reporters import render_json, render_markdown

result = Scanner(Path("tests/fixtures/sample_project"), use_cache=False).scan()
print(render_markdown(result))
print(render_json(result))
```

## Debugging the cache

```bash
deadcode scan --clear-cache          # wipe .deadcode_cache/
deadcode scan --no-cache             # bypass entirely
ls .deadcode_cache/                  # inspect per-plugin JSON
```

If a run seems to ignore your edits, remember the fingerprint is content-based: reverting a
file to identical bytes yields the same fingerprint. See [caching.md](caching.md).

## Linting

A Ruff config is present in `pyproject.toml` (`line-length = 100`, `target-version = py310`).
If you have Ruff installed:

```bash
ruff check .
```

Ruff is not currently enforced in CI; keep changes consistent with the existing style
regardless.

## Adding things

- New plugin → [plugin-system.md](plugin-system.md#adding-a-new-plugin)
- New reporter → [reporters.md](reporters.md#adding-a-reporter)
- New finding kind → update `models.py`, `terminal.py` labels, `health.py` weight, and (if
  whole-file) `fixer.py`.

## Writing tests

See [testing.md](testing.md).
