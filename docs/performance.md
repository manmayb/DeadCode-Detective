# Performance

> Complexity, memory, parallelism, and where the time actually goes.

## Cost model

A scan does, roughly:

1. **Discovery** — one `os.walk` of the repo: `O(files)`.
2. **Per-plugin analysis** — each plugin reads and parses the files it cares about.
3. **Aggregation + finalize** — `O(findings)`.

The dominant cost is step 2, specifically parsing.

## Complexity by plugin

| Plugin | Rough complexity | Notes |
|---|---|---|
| python | `O(Σ AST nodes)` | one `ast.parse` + walk per `.py` file |
| react | `O(Σ file bytes)` | multiple regex passes per JS/TS file |
| assets | `O(corpus × candidates)` | builds one text corpus, substring/regex search per asset |
| env | `O(Σ source bytes)` | regex usage scan across many source types |

The assets plugin is the one most sensitive to repo size: it concatenates all source-ish files
into a single in-memory corpus and searches it once per candidate asset.

## Memory

- The `Project` holds every non-ignored path plus a suffix index (`O(files)` pointers).
- The assets corpus holds the **concatenated text** of all source files simultaneously — the
  largest transient allocation on big repos.
- The cache serializes findings (small) to disk, not ASTs.

## Parallel execution

Plugins run under a `ThreadPoolExecutor` when `jobs > 1` and there is more than one plugin.
Worker count auto-resolves to `max(1, min(plugin_count, cpu, 4))`.

**Important GIL caveat:** parsing (AST walk, regex matching) is CPU-bound and holds the GIL, so
threads do **not** give linear speedup on parse-heavy repos. The parallelism mainly overlaps
**I/O** (reading files) and lets a slow plugin run alongside others. For CPU-bound gains a
process pool would be required — see [roadmap.md](roadmap.md). Rationale in
[scanner.md](scanner.md).

## Caching strategy & its trade-off

The [cache](caching.md) stores per-plugin findings keyed by a **content** fingerprint. This
makes repeat scans and CI (with `.deadcode_cache/` persisted) skip re-analysis. The trade-off:

- The fingerprint hashes every file's **contents**, so computing it reads the whole tree once
  even on a cache hit.
- The fingerprint is **whole-project**, so any single file change invalidates all plugins.

Net effect: caching wins when the expensive parse/analysis is avoided and the tree is
unchanged; it helps least on tiny repos where hashing dominates.

## Expected scaling

- Small/medium repos (hundreds–low thousands of files): sub-second to a few seconds.
- Large monorepos: bounded by parsing + the assets corpus size. Use `--ignore` aggressively to
  exclude vendored/generated trees, and persist the cache in CI.

> This section describes *characteristics*, not benchmarked numbers. No throughput figures are
> published because none have been measured under controlled conditions.

## Known bottlenecks

1. Whole-project cache fingerprint reads all files even on hits.
2. Assets corpus is rebuilt every scan and held entirely in memory.
3. GIL prevents CPU-bound parallel speedup.
4. JS/TS regex passes re-scan each file multiple times (one pass per pattern group).

## Future optimization opportunities

- Per-file (incremental) cache invalidation instead of whole-project.
- Stream/index the assets corpus instead of concatenating.
- Optional process-pool execution for CPU-bound plugins.
- Single-pass tokenization for the JS/TS parser (or a real parser — see
  [ADR-0002](adr/0002-regex-js-parser.md)).
