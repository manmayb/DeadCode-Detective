# ADR-0006: Repository-first, breadth-over-depth analysis

- **Status:** Accepted
- **Date:** 2026-01

## Context

Existing dead-code tools are usually **language-siloed**: `vulture` (Python), `ts-prune`
(TS exports), `knip` (JS/TS projects). Real repositories are polyglot — a monorepo accumulates
unused Python modules, React components, images, SQL, and env keys at the same time. Teams end
up running several tools with different configs and output formats, and asset/env debt often
goes uncovered entirely.

## Decision

Analyze the **repository as a whole** across domains with one CLI, one config, and one report.
Cover Python, JS/TS, assets, and env in a single scan, and summarize with a repo-wide health
score. Prefer **breadth** (many domains, reasonable heuristics) over **depth** (one language,
maximal precision) for the `0.x` line.

## Alternatives considered

- **Deep single-language tool** — compete head-on with `vulture`/`knip` on precision. Rejected:
  crowded, and it misses the cross-domain gap (assets/env, one unified score).
- **Orchestrate existing tools** — shell out to `vulture`, `knip`, etc. Rejected: heavy/
  fragile dependency and environment requirements, inconsistent output, no unified model.

## Consequences

- **Unique surface:** one command scores whole-repo hygiene across languages and assets
  (see the comparison in [PROJECT_SUMMARY.md](../../PROJECT_SUMMARY.md)).
- **Accepted trade-off:** per-language depth is lower than the specialists, especially JS/TS
  ([ADR-0002](0002-regex-js-parser.md), [limitations.md](../limitations.md)).
- Enables cross-domain features like a single health score and one CI gate.

## Future direction

Deepen per-domain accuracy over time (better parsers, reachability) **without** giving up the
unified, repository-first model. Tracked in [roadmap.md](../roadmap.md).
