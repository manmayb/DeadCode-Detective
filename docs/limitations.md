# Limitations & non-goals

> An honest inventory of what DeadCode Detective can and cannot do today (v0.4, Alpha).

Findings are **candidates**, not proof. This page is deliberately self-critical; read it before
wiring the tool into a blocking gate.

## Cross-cutting limitations

- **Static only.** No code is imported or executed, so anything resolved at runtime
  (dynamic imports, reflection, DI containers, plugin registries) is invisible.
- **Heuristic confidence varies by plugin** — see [detection-engine.md](detection-engine.md).
- **Whole-project cache fingerprint** — any file change invalidates all cached results.

## Python

| Limitation | Consequence |
|---|---|
| Symbol liveness is a global **name count**, not a call graph | Name collisions hide unused symbols (FN); dynamic use is missed (FP) |
| No scope/attribute-flow analysis | Methods used via polymorphism may be flagged if names don't appear as loads |
| Import resolution is best-effort | Unresolved imports create no graph edges |
| FastAPI detection is decorator + `include_router` based | Routers mounted dynamically look "dead" |

Common false positives: `__all__` re-exports, string/dynamic imports, framework-magic entry
points not in the allowlist.

## JS / TS (highest risk)

| Limitation | Consequence |
|---|---|
| Regex parser, no TypeScript compiler | Comments/strings resembling imports can miscount |
| Only `@/…` alias resolved | Other `tsconfig` `paths` / `~/` aliases → false positives |
| No reachability from entry points | A resolved-but-transitively-unused file may be missed |
| Weak on barrel files, Next.js app router, side-effect CSS imports | Framework conventions misjudged |

This is the area most likely to produce noise. See
[ADR-0002](adr/0002-regex-js-parser.md).

## Assets

- Pure substring/regex matching against a text corpus → misses computed/CDN/hashed URLs (FP)
  and can be fooled by coincidental name mentions (FN).
- Binary-only references are invisible.

## Env

- Dynamic access (`process.env[name]`), secrets managers, and pydantic fields auto-mapped
  without a string literal are missed (FP as "unused").
- Duplicate detection uses an opinionated prefix-alias table; it will not catch every synonym
  and may over-flag unrelated keys that normalize alike.

## Auto-fix

- Deletes **whole files only**; never edits content. Symbol-level debt must be removed by hand.
  See [auto-fix.md](auto-fix.md).

## Tooling / distribution

- Not published to PyPI or the VS Code Marketplace; both are dev-install today.
- No third-party plugin API (builtins only).
- No SARIF output or baseline/suppression file yet.

## Non-goals (by design)

DeadCode Detective is intentionally **not**:

- an AI/LLM product,
- a linter (style/correctness) or formatter,
- a runtime profiler or coverage tool,
- a deep semantic type-checker.

It trades depth for breadth and a tiny dependency footprint. See
[ADR-0006](adr/0006-repository-first-analysis.md) and the
[roadmap](roadmap.md) for where depth may increase over time.
