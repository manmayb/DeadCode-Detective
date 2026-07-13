# ADR-0001: Use the Python AST instead of runtime inspection

- **Status:** Accepted
- **Date:** 2026-01

## Context

To decide whether Python code is unused, we need to know what modules import what, and which
names are referenced. There are two broad approaches: **analyze source statically** (parse it)
or **inspect at runtime** (import modules and introspect objects, coverage, or import hooks).

The tool must be safe to run in CI on arbitrary branches, fast, and free of side effects.

## Decision

Analyze Python **statically** using the standard-library `ast` module. Build a per-module
`ModuleInfo` (imports, definitions, references, routes) and derive findings from it. Never
import or execute the target project.

## Alternatives considered

- **Runtime import + inspection** — import each module and inspect references. Rejected:
  importing arbitrary code executes side effects (network, filesystem, DB), is unsafe in CI,
  fails on missing optional deps, and conflates "unused" with "not imported in this run".
- **Coverage-based dead-code detection** — run the test suite and mark uncovered code.
  Rejected: measures *test* execution, not usage; requires a runnable, well-covered project;
  out of scope for a static, zero-config tool.
- **Third-party parser (e.g. tree-sitter, LibCST)** — richer trees. Rejected for the core:
  adds a dependency for something stdlib `ast` already does well for our needs
  ([ADR-0005](0005-minimal-dependencies.md)).

## Consequences

- **Safe & deterministic:** no code execution, no network, reproducible results.
- **Zero extra dependency** for Python analysis.
- **Accepted limitation:** static name-reference counting cannot see dynamic imports,
  reflection, or resolve a full call graph. Symbol liveness is approximate (see
  [detection-engine.md](../detection-engine.md) and [limitations.md](../limitations.md)).

## Future direction

Add optional call-graph / reachability analysis (still static) to improve symbol-level
precision, without ever moving to runtime import.
