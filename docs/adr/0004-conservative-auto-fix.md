# ADR-0004: Conservative, whole-file-only auto-fix

- **Status:** Accepted
- **Date:** 2026-01

## Context

Detection is heuristic and produces false positives ([limitations.md](../limitations.md)). An
auto-fix that edits code could, on a false positive, delete a live function, break a build, or
lose work. The cost of a wrong *report* is a moment of review; the cost of a wrong *rewrite* can
be severe.

## Decision

`--fix` deletes **entire unused files only**, and only for the safe kinds in `SAFE_FILE_KINDS`
(Python file, React component, JS file, image, SQL file, config file). It never edits file
contents (functions, classes, routes, env keys are always skipped). It refuses paths that
escape the project root, defaults to dry-run, and disables the cache when applying real
deletes.

## Alternatives considered

- **Symbol-level rewriting** (remove an unused function from a file) — high value, but requires
  AST-accurate edits and much higher detection confidence; a single false positive corrupts a
  file. Rejected for Alpha.
- **No auto-fix at all** — safest, but whole-file deletion is both safe (easy to review/revert
  via git) and genuinely useful. Rejected as too limiting.
- **Move-to-trash instead of delete** — marginal benefit over git history; adds complexity.
  Not adopted.

## Consequences

- **Safe by construction:** deletions are visible in a diff and revertible with git; nothing is
  rewritten in place.
- **Limited scope:** symbol-level debt must be cleaned up manually.
- Dry-run-first workflow is the documented default ([auto-fix.md](../auto-fix.md)).

## Future direction

Revisit symbol-level fixes only after detection confidence (especially call-graph reachability)
is high enough to make them safe, likely behind an explicit opt-in flag.
