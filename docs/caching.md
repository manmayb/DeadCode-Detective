# Caching

> How the incremental cache works, why it is content-based, and how to debug it.

**Module:** [`deadcode/core/cache.py`](../deadcode/core/cache.py)

## What is cached

Findings are cached **per plugin**. Each plugin's results are stored as a JSON file in
`.deadcode_cache/` named:

```text
<plugin-name>-<fingerprint[:16]>.json
```

The file contains the full fingerprint, the plugin name, and the serialized findings.

## The fingerprint

`ScanCache.fingerprint(files)` computes a single `SHA-256` over every scanned file:

```text
sha256(
  "deadcode-detective-v2-content\n" +
  for each file (sorted by path):
      relative_path + "\0" + size + "\0" + sha256(file_contents) + "\n"
)
```

Key points:

- **Content-based, not mtime-based.** The fingerprint hashes each file's *contents*, so it is
  stable across `git checkout`/`clone` (which rewrite `mtime`). This is what makes the cache
  useful in CI when `.deadcode_cache/` is persisted (e.g. `actions/cache`).
- **Whole-project fingerprint.** Every plugin is keyed by the same project-wide fingerprint,
  so *any* file change invalidates *all* plugins on the next run. This is a deliberate
  simplicity/correctness trade-off (see [ADR notes](#design-notes)).
- **Version prefix.** The `v2-content` prefix lets us invalidate every cache entry when the
  fingerprint algorithm changes.

## Cache flow

```mermaid
flowchart TD
    A[Scanner._run_plugin] --> B{cache enabled?}
    B -- no --> SCAN[plugin.scan]
    B -- yes --> FP[fingerprint all files]
    FP --> LK[look up plugin-<fp>.json]
    LK --> HIT{fingerprint + plugin match?}
    HIT -- yes --> RET[return cached findings]
    HIT -- no --> SCAN
    SCAN --> WR[delete stale plugin-*.json, write new]
    WR --> RET2[return findings]
```

## Lifecycle & files

- `ensure()` creates `.deadcode_cache/` and writes a `.gitignore` containing `*` so cache
  artifacts are never committed.
- `set_plugin()` first deletes stale `<plugin>-*.json` entries, then writes the fresh one.
- `get_plugin()` returns `None` on a miss, corrupt JSON, or fingerprint/plugin mismatch.
- `clear()` removes everything except `.gitignore` (also exposed via `--clear-cache`).

## When the cache is disabled

- `--no-cache` (or `cache = false` in config).
- Applying real deletes: `--fix` without `--dry-run` forces `no_cache` so the run does not
  read stale results after files are removed.

## Performance characteristics

Because the fingerprint hashes file **contents**, computing it reads every scanned file once.
For repeat scans of a large but unchanged tree, this cost is paid before the cache hit. The
win is avoiding re-parsing and re-analysis (the expensive part). See
[performance.md](performance.md) for the trade-off discussion.

## Debugging cache issues

| Symptom | Likely cause | Action |
|---|---|---|
| Stale findings after edits | you edited then reverted to identical bytes | expected — content is identical |
| Cache never hits in CI | `.deadcode_cache/` not persisted | add `actions/cache` (see [github-action.md](github-action.md)) |
| Want a clean run | any suspicion of corruption | `deadcode scan --clear-cache` then re-run, or `--no-cache` |
| Inspecting entries | need to see what was stored | open `.deadcode_cache/<plugin>-*.json` |

## Design notes

- A per-file (rather than per-project) fingerprint would allow partial invalidation and is a
  natural future optimization; today's model favors simplicity and correctness.
- The cache stores *findings*, not parsed ASTs, so format changes to `Finding` require a
  fingerprint-prefix bump to avoid deserializing old shapes.
