# Testing

> Test layout, the shared fixture, how to write new tests, and coverage expectations.

## Running the suite

```bash
pytest -q
pytest --cov=deadcode --cov-report=term-missing
```

`pyproject.toml` sets `testpaths = ["tests"]` and `pythonpath = ["."]`, so tests run from the
repo root without extra configuration.

## Layout

| File | Focus |
|---|---|
| `tests/test_project.py` | discovery, ignore rules, suffix indexing |
| `tests/test_python_parser.py` | AST parsing, reference counting (incl. default-arg refs) |
| `tests/test_scan.py` | end-to-end scan over the fixture, per-kind findings, JSON |
| `tests/test_phase3.py` | config/ignore, cache round-trip & invalidation, parallel==serial |
| `tests/test_phase4.py` | health score, fixer safety (dry-run, delete, path escape) |

## The sample project fixture

`tests/fixtures/sample_project/` is a deliberately messy mini-repo mixing:

- Python + FastAPI (`app/`) with used and unused modules, functions, classes, and a dead route,
- React/TS (`frontend/`) with used and unused components,
- assets (`public/`, `queries/`, `config/`) with referenced and orphaned files,
- an `.env` with used, unused, and duplicate keys.

Most end-to-end tests assert against known-unused entries (e.g. `old_helper.py`,
`OldButton.tsx`, `legacy.sql`, `UNUSED_SECRET`) and known-live ones (e.g. `active_users.sql`,
`API_KEY`) so both false positives and false negatives are guarded.

The fixture is intentionally excluded from the project's own self-scan
(`--ignore tests/fixtures/`).

## Patterns for new tests

**End-to-end against the fixture:**

```python
from pathlib import Path
from deadcode.core.scanner import Scanner
from deadcode.core.models import FindingKind

FIXTURE = Path(__file__).parent / "fixtures" / "sample_project"

def test_something():
    result = Scanner(FIXTURE, use_cache=False).scan()
    kinds = {f.kind for f in result.findings}
    assert FindingKind.UNUSED_SQL_FILE in kinds
```

**Isolated with a temp repo (`tmp_path`):**

```python
def test_ignore(tmp_path):
    (tmp_path / "keep.py").write_text("x = 1\n")
    result = Scanner(tmp_path, ignore=["keep.py"], use_cache=False).scan()
    assert not result.findings
```

Guidelines:
- Prefer `use_cache=False` in unit tests to avoid cross-test cache coupling.
- When testing a fix for a false positive, add a fixture/`tmp_path` case that fails before the
  fix and passes after (see the Typer-callback and `package.json`-entrypoint regression tests).
- Reporters are pure functions — assert on their returned strings.

## Coverage expectations

- Current line coverage is roughly **75%** (`pytest --cov=deadcode`). No hard gate is enforced
  in CI yet.
- Best-covered: core scanner, health, models, plugins. Least-covered: reporters
  (terminal/markdown/html) and `cli/main.py`, which are lightly exercised.
- New engine/logic code should ship with tests; UI-ish reporter code is lower priority but
  welcome.

## CI

`.github/workflows/ci.yml` runs `pytest -q` on Python **3.10** and **3.12**.
`.github/workflows/deadcode.yml` additionally runs the tool against this repository (the
self-scan), which must stay clean.
