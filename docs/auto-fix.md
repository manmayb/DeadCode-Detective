# Auto-fix

> The deliberately conservative fixer: it deletes whole unused files and nothing else.

**Module:** [`deadcode/core/fixer.py`](../deadcode/core/fixer.py) ·
**Rationale:** [ADR-0004](adr/0004-conservative-auto-fix.md)

## What it does

`apply_safe_fixes(result, dry_run=True, kinds=None)` walks the findings and deletes only
**entire files** whose kind is in `SAFE_FILE_KINDS`:

- `unused_python_file`
- `unused_react_component`
- `unused_js_file`
- `unused_image`
- `unused_sql_file`
- `unused_config_file`

## What it never does

- Never edits file **contents** (no removing functions, classes, routes, or env keys).
- Never touches symbol-level findings — those are collected into `report.skipped` for display.
- Never deletes a path that resolves **outside** the project root (explicitly refused).
- Never runs against the cache's real deletes with a stale cache (the CLI forces `--no-cache`
  when applying real fixes).

## Safety checks, in order

```mermaid
flowchart TD
    A[finding] --> K{kind in SAFE_FILE_KINDS?}
    K -- no --> SK[record as skipped]
    K -- yes --> D{path already handled?}
    D -- yes --> NX[skip duplicate]
    D -- no --> E{resolves inside root?}
    E -- no --> RF[refuse: path escapes root]
    E -- yes --> X{file exists?}
    X -- no --> NF[skip: not found]
    X -- yes --> DR{dry_run?}
    DR -- yes --> WD[report: would delete]
    DR -- no --> UL[unlink -> deleted / failed]
```

## Dry-run first

Dry-run is the **default** for `apply_safe_fixes`. Via the CLI:

```bash
deadcode scan --fix --dry-run   # preview
deadcode scan --fix             # apply
```

`--dry-run` alone (without `--fix`) also previews safe fixes.

## The `FixReport`

| Field / property | Meaning |
|---|---|
| `actions` | one `FixAction` per file considered (deleted / would-delete / skipped / refused) |
| `skipped` | unique symbol-level findings left untouched |
| `deleted_count` | actions that deleted **or** would delete (dry-run) |
| `applied_count` | actions that actually deleted |

Each `FixAction` records `path`, `kind`, `deleted`, `dry_run`, and a human `message`
(`"Would delete (dry-run)."`, `"Deleted."`, `"Refused: path escapes project root."`,
`"Skipped: file not found."`, or `"Failed: <error>"`).

## Why so conservative?

A false positive that only *reports* is cheap; a false positive that *rewrites code* can break
a build or lose work. Whole-file deletion is easy to review in a diff and trivial to revert
with git. Content-level fixes are out of scope until detection confidence is much higher — see
[ADR-0004](adr/0004-conservative-auto-fix.md) and [limitations.md](limitations.md).
