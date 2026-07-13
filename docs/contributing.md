# Contributing

> How to make your first contribution and get it merged.

Thanks for helping improve DeadCode Detective. This page is the detailed guide; the root
[`CONTRIBUTING.md`](../CONTRIBUTING.md) is a short pointer here.

## Code of conduct

By participating you agree to the [Code of Conduct](../CODE_OF_CONDUCT.md).

## First contribution

1. **Fork & clone** the repo.
2. **Set up** your environment ([development.md](development.md)):
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -e ".[dev]"
   ```
3. **Run the tests** to confirm a green baseline:
   ```bash
   pytest -q
   ```
4. **Create a branch**: `git switch -c fix/short-description`.
5. **Make the change** + add/adjust tests.
6. **Verify** locally (tests, and ideally a self-scan — see below).
7. **Open a PR** using the template. Link any related issue.

Good first issues: improving allowlists/heuristics, adding reporter tests, documentation fixes,
and reducing false positives with a fixture that reproduces them.

## What makes a good PR

- **Focused**: one logical change. Split unrelated work.
- **Tested**: new behavior has a test; bug fixes have a regression test.
- **Honest docs**: if behavior changes, update the relevant page in `docs/`. If code and docs
  disagree, fix whichever is wrong (usually the docs).
- **No new runtime dependencies** without discussion — a tiny footprint is a core value
  ([ADR-0005](adr/0005-minimal-dependencies.md)).
- **Preserves the public API** unless the PR is explicitly about changing it.

## Self-scan (dogfooding)

The project scans itself in CI. Before submitting, you can run:

```bash
deadcode scan --ignore tests/fixtures/
```

A clean result (health 100, exit 0) is the goal. If you legitimately add code the heuristics
misread, prefer improving the heuristic or allowlist over adding broad ignores.

## Common contribution recipes

| I want to… | Start at |
|---|---|
| Add a detector | [plugin-system.md](plugin-system.md#adding-a-new-plugin) |
| Add a report format | [reporters.md](reporters.md#adding-a-reporter) |
| Reduce a false positive | [detection-engine.md](detection-engine.md) + a fixture |
| Fix caching behavior | [caching.md](caching.md) |
| Cut a release | [release-process.md](release-process.md) |

## Commit & PR conventions

- Write imperative, present-tense commit subjects ("Add env alias for REDIS_/CACHE_").
- Keep the subject ≤ ~72 chars; explain *why* in the body when non-obvious.
- Reference issues with `Fixes #NN` where applicable.

## Review

Maintainers look for: correctness, test coverage, no accidental behavior/API changes, and docs
kept in sync. CI (tests on 3.10 & 3.12, plus the self-scan) must pass.
