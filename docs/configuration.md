# Configuration

> Every way to control a scan: ignore rules and settings from files and the CLI.

**Modules:** [`config.py`](../deadcode/core/config.py), [`project.py`](../deadcode/core/project.py)

## Sources & precedence

Configuration is merged from three sources (CLI wins):

1. `.deadcodeignore` (ignore patterns only)
2. `[tool.deadcode-detective]` (or `[tool.deadcode]`) in `pyproject.toml`
3. CLI flags

Ignore patterns from all sources are **concatenated and de-duplicated** (order preserved).
Scalar settings (jobs/cache/fail) follow last-writer-wins with CLI on top.

## The `Config` object

| Field | Default | Meaning |
|---|---|---|
| `ignore` | `[]` | ignore patterns |
| `jobs` | `0` | worker count; `0` = auto |
| `cache` | `True` | enable incremental cache |
| `cache_dir` | `.deadcode_cache` | cache directory name |
| `fail_on_findings` | `True` | exit 1 when findings exist |

## `pyproject.toml`

```toml
[tool.deadcode-detective]
ignore = ["tests/", "migrations/"]
jobs = 4
cache = true
cache_dir = ".deadcode_cache"
fail_on_findings = true
```

Both `[tool.deadcode-detective]` and `[tool.deadcode]` are accepted (the former takes
precedence). On Python 3.10 TOML is read via `tomli`; 3.11+ uses stdlib `tomllib`. If neither
is available, TOML settings are silently skipped (ignore files still work).

## `.deadcodeignore`

Gitignore-style, one pattern per line; blank lines and `#` comments are ignored.

```text
# comments allowed
tests/
migrations/
*.generated.ts
/build
```

## Ignore matching semantics (`path_matches`)

Patterns are matched against the **POSIX relative path** and the **basename**:

| Pattern | Matches | Notes |
|---|---|---|
| `tests/` | `tests`, `tests/**` | trailing slash = directory subtree |
| `/build` | root `build` only | leading slash = root-anchored |
| `*.min.js` | any `*.min.js` | glob on path or basename |
| `**/vendor` | nested `vendor` | `**` handled by fnmatch |
| `secret` | any path segment named `secret` | bare name matches any segment |

## Always-ignored by default

Independent of your config, discovery prunes common noise:

- **Directories:** `.git`, `.hg`, `.svn`, `.venv`, `venv`, `env`, `node_modules`,
  `__pycache__`, `.mypy_cache`, `.pytest_cache`, `.ruff_cache`, `.tox`, `.nox`, `dist`,
  `build`, `coverage`, `htmlcov`, `.deadcode_cache`, `.idea`, `.vscode`, `*.egg-info`.
- **Globs:** `*.min.js`, `*.min.css`, `*.map`, `*.lock`, `package-lock.json`, `yarn.lock`,
  `pnpm-lock.yaml`.

## CLI overrides

| Flag | Effect |
|---|---|
| `--ignore/-i PATTERN` | add an ignore pattern (repeatable) |
| `--jobs/-j N` | set worker count |
| `--no-cache` | disable cache for this run |
| `--clear-cache` | clear cache and exit |
| `--no-fail` | force exit 0 even with findings |

Full flag list: [cli-reference.md](cli-reference.md).

## Example: strict CI, quiet locally

`pyproject.toml`:

```toml
[tool.deadcode-detective]
ignore = ["tests/", "docs/"]
jobs = 4
```

CI run (fail the build on findings — the default):

```bash
deadcode scan
```

Local exploratory run (never fail, skip cache):

```bash
deadcode scan --no-fail --no-cache -i examples/
```

More: [`examples/`](../examples/).
