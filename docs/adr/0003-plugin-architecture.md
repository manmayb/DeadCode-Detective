# ADR-0003: Plugin architecture with a fixed builtin order

- **Status:** Accepted
- **Date:** 2026-01

## Context

The tool detects several unrelated kinds of dead code (Python symbols, JS/TS modules, assets,
env keys). These detectors differ wildly in technique and confidence. We need a structure that
keeps them independent, testable, and easy to extend, while producing deterministic output.

## Decision

Define a single `Plugin` abstract base class (`supported_extensions()` + `scan(project)`), and
run a **fixed, ordered set** of builtin plugins registered in `plugin_manager.py`:

```text
python → react → assets → env
```

Each plugin is a pure function of the read-only `Project` and returns `Finding` objects. The
scanner aggregates them and re-imposes registration order even when running in parallel.

## Alternatives considered

- **One monolithic analyzer** — simpler wiring, but couples unrelated techniques, making tests
  and changes fragile. Rejected.
- **Dynamic/entry-point plugin discovery** — flexible for third parties, but adds complexity
  and a stability surface we are not ready to commit to in Alpha. Deferred.
- **Unordered/parallel-by-default with nondeterministic output** — rejected; reproducible
  output matters for CI diffs and snapshot tests.

## Consequences

- **Clear boundaries:** each detector lives in its own module with its own tests.
- **Deterministic output:** the fixed order also encodes a confidence gradient (AST first,
  text-corpus/env heuristics last).
- **Extensible internally:** adding a plugin is a localized change
  ([plugin-system.md](../plugin-system.md)).
- **Accepted limitation:** no third-party plugin API yet — external detectors must be added as
  builtins.

## Future direction

Add entry-point-based discovery so external packages can register plugins without editing the
manager. Tracked in [roadmap.md](../roadmap.md).
