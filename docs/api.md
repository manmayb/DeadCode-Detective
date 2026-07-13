# API reference

> Public Python surface for extending and embedding DeadCode Detective.

This page documents the **stable-ish** programmatic API used by the CLI, tests, GitHub Action,
and VS Code extension. The CLI remains the primary interface; these types are the extension
points.

## Quick map

| Class / function | Module | Role |
|---|---|---|
| `Scanner` | `deadcode.core.scanner` | Orchestrates a full scan |
| `Project` | `deadcode.core.project` | Indexed repository snapshot |
| `Plugin` | `deadcode.core.plugin` | Detector contract |
| `PluginManager` | `deadcode.core.plugin_manager` | Builtin plugin registry |
| `ScanCache` | `deadcode.core.cache` | Incremental findings cache |
| `Config` | `deadcode.core.config` | Merged scan settings |
| `ScanResult` | `deadcode.core.models` | Aggregated output |
| `Finding` / `FindingKind` | `deadcode.core.models` | Individual results |
| `apply_safe_fixes` | `deadcode.core.fixer` | Whole-file deletion |
| `compute_health` | `deadcode.core.health` | 0–100 health score |
| `write_report` | `deadcode.reporters` | Render reports |

## Typical lifecycle

```mermaid
sequenceDiagram
  participant Caller
  participant Scanner
  participant Project
  participant Plugin
  participant Cache
  participant ScanResult

  Caller->>Scanner: scan()
  Scanner->>Project: discover(root)
  loop each plugin
    Scanner->>Cache: get_plugin(name, files)
    alt cache hit
      Cache-->>Scanner: findings
    else cache miss
      Scanner->>Plugin: scan(project)
      Plugin-->>Scanner: findings
      Scanner->>Cache: set_plugin(...)
    end
    Scanner->>ScanResult: add(findings)
  end
  Scanner->>ScanResult: finalize()
  ScanResult-->>Caller: ScanResult
```

## `Scanner`

**Module:** `deadcode.core.scanner.Scanner`

Coordinates repository scanning: discovers files, runs plugins (serial or parallel), merges
findings, estimates removable LOC, and finalizes health/risk metrics.

**Collaborators:** `Project`, `PluginManager`, `ScanCache`, `Config`.

**Thread safety:** One `Scanner` instance per `scan()` call. Plugins receive a read-only
`Project` and must not mutate shared state. Parallel runs reorder results back to plugin
registration order for determinism.

```python
from pathlib import Path
from deadcode.core.scanner import Scanner

result = Scanner(Path("."), ignore=["tests/"], use_cache=False).scan()
print(result.health_score, len(result.findings))
```

| Parameter | Default | Notes |
|---|---|---|
| `root` | required | Repository or subdirectory |
| `ignore` | `None` | Extra patterns merged into config |
| `plugins` | builtins | Custom `PluginManager` for tests/extensions |
| `config` | `load_full_config(root)` | Base config before CLI-style merges |
| `jobs` | auto | `0`/`None` → `min(plugins, cpu, 4)` |
| `use_cache` | from config | `False` disables cache |

## `Project`

**Module:** `deadcode.core.project.Project`

Ignore-aware file index built once per scan. Plugins query by extension via
`files_with_extensions()` and read contents via `read_text()`.

**Lifecycle:** `Project.discover(root, ignore=...)` → passed to every `plugin.scan(project)`.

**Thread safety:** Immutable after discovery for the duration of a scan (plugins should treat
it as read-only).

| Method | Returns | Purpose |
|---|---|---|
| `discover(root, ignore=...)` | `Project` | Walk tree, apply ignores, build suffix index |
| `files_with_extensions(exts)` | `list[Path]` | Sorted unique paths matching extensions |
| `relative(path)` | `str` | POSIX path relative to root |
| `read_text(path)` | `str \| None` | UTF-8 read with replacement on errors |
| `line_count(path)` | `int` | Line count for LOC estimates |

Built-in walk exclusions include `.git`, `node_modules`, `.venv`, `__pycache__`,
`.deadcode_cache`, and common lockfiles. User patterns come from `Config.ignore`.

## `Plugin`

**Module:** `deadcode.core.plugin.Plugin`

Abstract base for detectors.

```python
class MyPlugin(Plugin):
    name = "myplugin"

    def supported_extensions(self) -> list[str]:
        return [".foo"]

    def scan(self, project: Project) -> list[Finding]:
        ...
```

| Member | Contract |
|---|---|
| `name` | Unique, stable string (cache filenames, `plugins_run`) |
| `supported_extensions()` | Informational; scanner does not filter by it |
| `scan(project)` | **Pure:** no writes, no network; return `Finding` list |
| `report()` | Optional summary string (defaults to `name`) |

**Extension point:** Pass a custom `PluginManager(plugins=[...])` into `Scanner`. There is no
entry-point discovery yet — builtins are hard-coded in `load_builtin_plugins()`.

## `PluginManager`

**Module:** `deadcode.core.plugin_manager.PluginManager`

| Method | Returns |
|---|---|
| `all()` | Copy of registered plugins |
| `by_name(name)` | Plugin or `None` |

Default order: `python` → `react` → `assets` → `env`.

## `ScanCache`

**Module:** `deadcode.core.cache.ScanCache`

Disk cache of per-plugin findings keyed by a **content** fingerprint
(`relpath + size + SHA-256(contents)`). See [caching.md](caching.md).

| Method | Purpose |
|---|---|
| `fingerprint(files)` | Memoized project-wide digest |
| `get_plugin(name, files)` | Cached findings or `None` |
| `set_plugin(name, files, findings)` | Write JSON, prune stale plugin files |
| `clear()` | Delete cache entries (keeps `.gitignore`) |

**Thread safety:** Not designed for concurrent writes from multiple processes; one scanner
instance per process is the expected model.

## `Config`

**Module:** `deadcode.core.config`

| Field | Default | Source |
|---|---|---|
| `ignore` | `[]` | `.deadcodeignore`, `pyproject.toml`, CLI |
| `jobs` | `0` (auto) | `pyproject.toml`, CLI `--jobs` |
| `cache` | `True` | `pyproject.toml`, CLI `--no-cache` |
| `cache_dir` | `.deadcode_cache` | `pyproject.toml` |
| `fail_on_findings` | `True` | `pyproject.toml`, CLI `--no-fail` |

| Function | Purpose |
|---|---|
| `load_full_config(root)` | Merge file-based settings |
| `path_matches(rel, pattern)` | gitignore-style matching |
| `Config.merge_cli(...)` | Apply CLI overrides |

## `Finding` and `FindingKind`

**Module:** `deadcode.core.models`

`Finding` is an immutable dataclass:

| Field | Type | Notes |
|---|---|---|
| `kind` | `FindingKind` | Drives weighting, labels, safe-fix eligibility |
| `name` | `str` | Display name |
| `path` | `str` | Project-relative POSIX path |
| `reason` | `str` | Human explanation |
| `line` | `int \| None` | 1-based when applicable |
| `plugin` | `str` | Producer plugin name |
| `meta` | `dict` | Extra data (e.g. route method) |

`FindingKind` values are stable string enums used in JSON output and cache files.

## `ScanResult`

**Module:** `deadcode.core.models.ScanResult`

Mutable aggregate produced by `Scanner.scan()` after `finalize()`.

| Field | Set by |
|---|---|
| `findings` | `add()` during plugin merge |
| `stats` | `add()` counters + LOC |
| `risk_score` | `finalize()` — `NONE`/`LOW`/`MEDIUM`/`HIGH` |
| `estimated_cleanup_minutes` | `finalize()` — `~2 min × findings` heuristic |
| `health_*` | `finalize()` via `compute_health()` |
| `plugins_run` | Scanner, in registration order |

## `apply_safe_fixes`

**Module:** `deadcode.core.fixer`

Deletes **whole unused files** only. Symbol-level findings are skipped.

```python
from deadcode.core.fixer import apply_safe_fixes

report = apply_safe_fixes(result, dry_run=True)
for action in report.actions:
    print(action.path, action.message)
```

Safe kinds: `unused_python_file`, `unused_react_component`, `unused_js_file`,
`unused_image`, `unused_sql_file`, `unused_config_file`.

Refuses paths that escape `result.root`. See [auto-fix.md](auto-fix.md).

## `compute_health`

**Module:** `deadcode.core.health.compute_health`

Deterministic 0–100 score from weighted findings + capped LOC debt, with large-repo
softening (`file_count > 100`). Weights in `KIND_WEIGHTS` — see [health-score.md](health-score.md).

## Reporters

**Module:** `deadcode.reporters`

| Function | Output |
|---|---|
| `render_terminal(result)` | Rich-friendly plain text |
| `render_json(result)` | JSON string |
| `render_markdown(result)` | Markdown |
| `render_html(result)` | Self-contained HTML |
| `render_github(result)` | GitHub Markdown + `::warning` lines |
| `write_report(result, fmt, path=None)` | Dispatch + optional file write |

All reporters are **pure** functions of `ScanResult` (terminal printing is separate in the
CLI). See [reporters.md](reporters.md).

## Parsers (internal but useful for debugging)

| Module | Entry | Output model |
|---|---|---|
| `deadcode.parsers.python_parser` | `parse_python_module(root, path, source)` | `ModuleInfo` |
| `deadcode.parsers.js_parser` | `parse_js_module(path, source)` | `JsModuleInfo` |

Not part of the formal extension API, but stable enough for plugin authors and tests.

## Version

```python
from deadcode import __version__  # "0.4.0"
```

## What is *not* public API yet

- Third-party plugin discovery / entry points
- SARIF or Code Scanning upload helpers
- Baseline / suppression files
- Language Server Protocol integration

See [roadmap.md](roadmap.md) for planned work.
