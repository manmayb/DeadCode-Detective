# Roadmap

This is a high-level pointer. The detailed, maintained roadmap lives in
**[docs/roadmap.md](docs/roadmap.md)**.

Items are directions, **not dated commitments** — this is Alpha software.

## Near-term

- Improve JS/TS accuracy (`tsconfig` path aliases, barrel files, framework routing).
- Baseline file + inline `# deadcode: ignore` suppressions for incremental CI adoption.
- Publish to PyPI (`pip install deadcode-detective`).

## Mid-term

- Real JS/TS parsing (TypeScript compiler API or tree-sitter) behind an optional extra.
- Third-party plugin API (entry-point discovery).
- SARIF output; VS Code Marketplace release.

## Longer-term

- Call-graph / reachability analysis for Python symbol liveness.
- Per-file incremental cache invalidation.
- Optional process-pool execution for CPU-bound plugins.
- Additional language plugins.

## Non-goals

No AI/LLM analysis, linting, formatting, or runtime instrumentation. See
[docs/limitations.md](docs/limitations.md#non-goals-by-design).
