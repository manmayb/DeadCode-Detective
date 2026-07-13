# Scanner

> Orchestration: discovery, plugin execution, caching, and result assembly.

**Module:** [`deadcode/core/scanner.py`](../deadcode/core/scanner.py)

## Responsibilities

The `Scanner` is the single coordinator. It:

1. Merges config (file + CLI) into an effective `Config`.
2. Discovers the project (`Project.discover`).
3. Decides serial vs. parallel execution.
4. Runs each plugin (through the cache when enabled).
5. Estimates removable LOC per finding.
6. Finalizes risk + health into a `ScanResult`.

## Construction

```python
Scanner(
    root,                # Path to scan
    ignore=None,         # extra ignore patterns (merged with file config)
    plugins=None,        # PluginManager (defaults to builtins)
    config=None,         # base Config (defaults to load_full_config(root))
    jobs=None,           # worker count (None/0 = auto)
    use_cache=None,      # True/False/None (None keeps config value)
)
```

CLI values are merged on top of file config via `Config.merge_cli(...)`.

## Execution model

```python
def scan(self) -> ScanResult:
    project = Project.discover(self.root, ignore=self.config.ignore)
    cache = ScanCache(...) if self.config.cache else None
    plugins = self.plugin_manager.all()
    jobs = self._resolve_jobs(len(plugins))
    # serial if jobs <= 1 or a single plugin, else ThreadPoolExecutor
    ...
    result.finalize(file_count=len(project.files))
    return result
```

### Worker count

`_resolve_jobs()`:

- If `config.jobs > 0`: use it verbatim.
- Else auto: `max(1, min(plugin_count, cpu_count, 4))`.

The cap of 4 reflects that there are only four builtin plugins and that parsing is CPU-bound
under the GIL — see [performance.md](performance.md).

### Serial vs. parallel

- **Serial** when `jobs <= 1` **or** there is only one plugin.
- **Parallel** otherwise, via `ThreadPoolExecutor(max_workers=jobs)`. Results are collected as
  futures complete but **re-ordered to plugin registration order** before aggregation, so
  output is deterministic regardless of scheduling.

```mermaid
flowchart TD
    A[scan] --> B{jobs<=1 or 1 plugin?}
    B -- yes --> S[run plugins serially]
    B -- no --> P[ThreadPoolExecutor]
    P --> R[reorder to registration order]
    S --> AG[aggregate findings]
    R --> AG
    AG --> F[finalize risk + health]
```

## Per-finding LOC estimate

`_loc_for()` counts lines only for whole-file findings (kinds ending in `_file` or containing
`component`). Symbol-level findings contribute 0 LOC. This feeds `potential_loc_removed` and
the health LOC penalty.

## Thread safety

- The `Project` is read-only during scanning.
- Each plugin runs exactly one `scan()` and must not share mutable state.
- The `ScanCache` writes one JSON file per plugin; in parallel mode each worker writes a
  distinct filename (`<plugin>-<fp>.json`), so there is no write contention across plugins.

## Return value

A [`ScanResult`](../deadcode/core/models.py) with findings, `stats`, `risk_score`,
`estimated_cleanup_minutes`, `plugins_run`, and health fields. See
[health-score.md](health-score.md) for finalization math.
