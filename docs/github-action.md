# GitHub Action

> The packaged composite action, its inputs/outputs, and how PR comments work.

**Action:** [`.github/actions/deadcode-detective/action.yml`](../.github/actions/deadcode-detective/action.yml) ·
**Reference workflow:** [`.github/workflows/deadcode.yml`](../.github/workflows/deadcode.yml)

## What it does

The composite action:

1. Sets up Python (`actions/setup-python`).
2. Installs the package from the checked-out workspace (`pip install "${{ github.workspace }}"`).
3. Runs `deadcode scan <path> --github <args>` and tees output to `deadcode-report.md`.
4. Counts findings by grepping `::warning ` lines and extracts the health score.
5. Writes a step summary and sets outputs.
6. Optionally posts/updates a **sticky** PR comment via `actions/github-script`.

## Inputs

| Input | Default | Description |
|---|---|---|
| `path` | `.` | Directory to scan |
| `args` | `""` | Extra CLI args (e.g. `--ignore tests/ --no-fail`) |
| `python-version` | `3.12` | Python for the runner |
| `comment-on-pr` | `true` | Post/update a PR comment with the report |

## Outputs

| Output | Description |
|---|---|
| `findings` | Number of findings (count of `::warning` lines) |
| `health-score` | Repository health score (0–100) parsed from the report |

## Exit behavior

The action preserves the CLI exit status (`set +e` then `exit $status`). So by default the job
**fails when findings exist**. Pass `--no-fail` in `args` to keep the job green while still
posting the report.

## Sticky PR comments

The report begins with the marker `<!-- deadcode-detective-report -->`. The `github-script`
step lists existing comments, finds the one containing the marker, and **updates** it if
present (otherwise creates one). This keeps a single, always-current comment per PR instead of
a new comment each run. Required permissions: `pull-requests: write` and `issues: write`.

## Minimal usage

```yaml
name: DeadCode Detective
on:
  pull_request:
  push:
    branches: [main]
jobs:
  scan:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pull-requests: write
      issues: write
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/deadcode-detective
        with:
          path: "."
          args: "--ignore tests/fixtures/"
          comment-on-pr: "true"
```

## Persisting the cache across runs

Because the [cache fingerprint is content-based](caching.md), persisting `.deadcode_cache/`
lets fresh checkouts reuse prior results:

```yaml
      - uses: actions/checkout@v4
      - name: Cache DeadCode Detective scan data
        uses: actions/cache@v4
        with:
          path: .deadcode_cache
          key: deadcode-${{ runner.os }}-${{ hashFiles('**/*') }}
          restore-keys: |
            deadcode-${{ runner.os }}-
      - uses: ./.github/actions/deadcode-detective
        with:
          path: "."
          args: "--ignore tests/fixtures/"
```

This is exactly what the repo's own [`deadcode.yml`](../.github/workflows/deadcode.yml) does.

## Dogfooding

The reference workflow scans this repository (ignoring `tests/fixtures/`) **without**
`--no-fail`, so the project's own CI fails if DeadCode Detective finds dead code in itself. A
runnable copy for downstream users lives at
[`examples/workflows/deadcode.yml`](../examples/workflows/deadcode.yml).

A copy-paste example is also in [`examples/workflows/`](../examples/workflows/).
