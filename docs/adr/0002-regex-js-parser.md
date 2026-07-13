# ADR-0002: Use a regex JS/TS parser in v0.x

- **Status:** Accepted
- **Date:** 2026-01

## Context

DeadCode Detective aims to cover JS/TS/React alongside Python without dragging in a Node.js
toolchain. A proper analysis would use the TypeScript compiler API or a parser like tree-sitter
or Babel — all of which imply a Node runtime and/or a heavyweight native dependency, and would
break the "pure Python, tiny footprint" promise ([ADR-0005](0005-minimal-dependencies.md)).

## Decision

For the `0.x` line, extract JS/TS imports and exports with **regular expressions**
(`parsers/js_parser.py`). Resolve relative specifiers and the common `@/…` alias against
project files. No TypeScript compiler, no Node dependency.

## Alternatives considered

- **TypeScript compiler API** — most accurate, but requires Node and a large dependency, and a
  cross-process bridge from Python. Deferred to a later version behind an optional extra.
- **tree-sitter (via `py-tree-sitter`)** — good parsing without Node, but adds a native
  dependency and grammar management. Reconsidered for a future release.
- **Babel** — Node-based; same objections as the TS compiler.

## Consequences

- **Zero JS toolchain dependency**; the whole tool stays `pip install` and pure Python.
- **Lower accuracy:** the regex parser cannot fully understand `tsconfig` path aliases, barrel
  files, framework file-based routing, or strings/comments that resemble imports. This is the
  project's **highest-risk detection area** (see [limitations.md](../limitations.md)).
- Detection is file-granular, not symbol-granular, for JS/TS.

## Future direction

Introduce a real parser (TS compiler API or tree-sitter) behind an optional dependency, using
it when present and falling back to regex otherwise. Tracked in [roadmap.md](../roadmap.md).
