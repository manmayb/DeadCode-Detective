# Roadmap

> Direction, not commitments. Items are ordered by rough priority within each horizon.

This mirrors the root [`ROADMAP.md`](../ROADMAP.md) with more detail. Nothing here is a dated
promise; Alpha software changes quickly.

## Guiding principles

- Increase **accuracy** before adding surface area.
- Keep the runtime dependency footprint tiny.
- Never make auto-fix riskier than "delete a whole file you can restore from git".

## Near-term

- **JS/TS accuracy**: `tsconfig` `paths` aliases; better barrel-file and framework-router
  handling. (Bridge toward a real parser — see below.)
- **Baseline / suppressions**: a baseline file and inline `# deadcode: ignore` comments so
  teams can adopt the CI gate incrementally.
- **Packaging**: publish to PyPI so installation is `pip install deadcode-detective`.

## Mid-term

- **Real JS/TS parsing**: TypeScript compiler API or tree-sitter behind an optional extra, to
  replace the regex parser where available ([ADR-0002](adr/0002-regex-js-parser.md)).
- **Third-party plugin API**: entry-point discovery so external detectors can register without
  editing `plugin_manager.py` ([plugin-system.md](plugin-system.md)).
- **SARIF output**: for GitHub code scanning and other dashboards.
- **VS Code Marketplace** release; investigate a Language Server for incremental analysis.

## Longer-term / exploratory

- Call-graph / reachability analysis for Python symbol liveness.
- Per-file incremental cache invalidation ([caching.md](caching.md)).
- Optional process-pool execution for CPU-bound plugins ([performance.md](performance.md)).
- Additional language plugins (Go, Rust, …) following the existing contract.

## Explicit non-goals

See [limitations.md](limitations.md#non-goals-by-design). In short: no AI/LLM analysis, no
linting/formatting, no runtime instrumentation.

## Versioning

The project follows [semantic versioning](release-process.md#versioning). While in `0.x`
(Alpha), minor versions may include breaking changes; treat the docs and `__version__` as the
source of truth for what a release contains.
