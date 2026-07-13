# CLI reference

> Complete reference for the `deadcode` command.

**Entry point:** `deadcode = "deadcode.cli.main:app"` (console script) ·
**Module:** [`deadcode/cli/main.py`](../deadcode/cli/main.py)

The CLI is built with [Typer]. There is **one command** — `scan` — plus global `--version`.
"Fix" and "cache" are **flags on `scan`**, not separate subcommands.

## Synopsis

```text
deadcode [--version|-V]
deadcode scan [PATH] [OPTIONS]
```

Running `deadcode` with no arguments prints help (`no_args_is_help`).

## `scan`

Scan a project for unused code and assets.

### Argument

| Argument | Default | Notes |
|---|---|---|
| `PATH` | `.` | Repository or subdirectory. Must exist and be a directory. |

### Output format options (mutually exclusive; terminal is default)

| Flag | Description |
|---|---|
| `--json` | Emit JSON to stdout ([schema](reporters.md#json)) |
| `--markdown` | Emit Markdown to stdout |
| `--html` | Emit a self-contained HTML report to stdout |
| `--github` | Emit GitHub-flavored Markdown with `::warning` annotations |

If more than one is passed, precedence is `json > markdown > html > github`.

### Other options

| Flag | Alias | Default | Description |
|---|---|---|---|
| `--output` | `-o` | – | Write the report to a file instead of / in addition to stdout |
| `--verbose` | `-v` | off | Show all findings and reasons (terminal caps at 15/kind otherwise) |
| `--ignore` | `-i` | – | Ignore pattern; repeatable; merges with file config |
| `--jobs` | `-j` | auto | Parallel plugin workers |
| `--no-cache` | | off | Disable the incremental cache |
| `--clear-cache` | | off | Clear the cache and exit 0 |
| `--fix` | | off | Delete unused **files** (whole files only) |
| `--dry-run` | | off | With `--fix` (or alone), preview deletions without writing |
| `--no-fail` | | off | Always exit 0 even when findings exist |

### Global

| Flag | Alias | Description |
|---|---|---|
| `--version` | `-V` | Print `deadcode-detective <version>` and exit |

## Exit codes

| Code | When |
|---|---|
| `0` | No findings, **or** `--no-fail`, **or** `--clear-cache`, **or** `--version` |
| `1` | Findings exist and `fail_on_findings` is true (the default) |
| `2` | Usage error (bad flag / missing directory) — from Typer/Click |

> The default `exit 1` on findings is what makes `deadcode scan` a CI gate. Disable per-run
> with `--no-fail` or permanently with `fail_on_findings = false` in `pyproject.toml`.

## Reporters

Choose exactly one output format. Behavior and schemas are documented in
[reporters.md](reporters.md).

## Fix workflow (`--fix` / `--dry-run`)

`--fix` deletes only whole unused files of the safe kinds. Always preview first:

```bash
deadcode scan --fix --dry-run   # show what would be deleted
deadcode scan --fix             # actually delete
```

`--dry-run` on its own also previews safe fixes. When applying real deletes, the cache is
disabled automatically. Full safety model: [auto-fix.md](auto-fix.md).

## Cache management

```bash
deadcode scan --no-cache        # ignore cache this run
deadcode scan --clear-cache     # wipe .deadcode_cache/ and exit
```

See [caching.md](caching.md).

## Examples

```bash
# Basic scan (fails CI if anything is found)
deadcode scan

# Human-friendly, everything visible
deadcode scan --verbose

# Machine-readable
deadcode scan --json -o report.json

# Ignore paths, use 4 workers
deadcode scan -i tests/ -i migrations/ -j 4

# Non-failing exploratory run
deadcode scan --no-fail

# Preview then apply safe deletions
deadcode scan --fix --dry-run
deadcode scan --fix
```

## CI usage

```yaml
# Minimal: fail the job when dead code is found
- run: pip install deadcode-detective
- run: deadcode scan --ignore tests/
```

For the packaged composite action and PR comments, see
[github-action.md](github-action.md).

[Typer]: https://typer.tiangolo.com/
