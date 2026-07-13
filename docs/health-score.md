# Health score & risk model

> How the 0–100 score, letter grade, and risk band are computed.

**Modules:** [`health.py`](../deadcode/core/health.py),
[`models.py`](../deadcode/core/models.py) (`ScanResult.finalize`)

## The score in one paragraph

Start at **100**. Subtract a weight for every finding, plus a capped penalty for removable
LOC. Soften the total for large repositories. Clamp to `[0, 100]` and map to a letter grade.
The score is **deterministic** — the same `ScanResult` always yields the same number.

## Penalty weights

Each finding subtracts a weight (`KIND_WEIGHTS`). These are the real values in the code:

| Finding kind | Weight |
|---|---|
| `unused_python_file` | 4.0 |
| `unused_js_file` | 3.5 |
| `unused_react_component` | 3.5 |
| `unused_sql_file` | 3.0 |
| `unused_fastapi_route` | 2.5 |
| `unused_class` | 2.0 |
| `unused_config_file` | 2.0 |
| `unused_function` | 1.5 |
| `unused_image` | 1.5 |
| `unused_env_var` | 1.0 |
| `duplicate_env_var` | 0.5 |

The weighting favors **whole-file debt** over incidental noise: one unused Python file (4.0)
costs 8× a duplicate env key (0.5). Unknown kinds default to weight `1.0`.

## LOC penalty

```text
loc_penalty = min(25.0, potential_loc_removed / 80.0)
```

Roughly 80 removable lines cost 1 point, capped at 25 points so a single huge file cannot
dominate the score.

## Large-repo softening

```text
if file_count > 100:
    scale = max(0.35, 100 / file_count)
penalty = raw_penalty * scale
```

A few unused files in a 10k-file monorepo should not tank the score, so the total penalty is
scaled down (never below 35%). Small repos (`file_count <= 100`) are unscaled.

## Final score & grades

```text
score = clamp(round(100 - penalty), 0, 100)
```

| Score | Grade | Label |
|---|---|---|
| ≥ 97 | A+ | Excellent |
| ≥ 90 | A | Excellent |
| ≥ 80 | B | Good |
| ≥ 70 | C | Fair |
| ≥ 55 | D | Poor |
| < 55 | F | Critical |

The `HealthScore` also carries a `deductions` map (per-kind totals plus `loc_debt`), surfaced
in JSON/GitHub reports for transparency.

## Worked example

5 unused Python files, 20 removable LOC each (100 total), in a 50-file repo:

```text
raw   = 5 * 4.0 = 20.0
loc   = min(25, 100/80) = 1.25
scale = 1.0            (file_count <= 100)
score = round(100 - (20.0 + 1.25)) = 79  → grade B (Good)
```

## Risk band (separate from health)

`ScanResult.finalize()` also assigns a coarse risk band from finding count and removable LOC:

| Band | Condition |
|---|---|
| `NONE` | 0 findings |
| `LOW` | `< 20` findings and `< 500` LOC |
| `MEDIUM` | `< 80` findings and `< 3000` LOC |
| `HIGH` | otherwise |

## Cleanup estimate

A heuristic `~2 minutes × findings`, with per-band floors (5 / 20 / 45 minutes for
LOW / MEDIUM / HIGH; 0 when clean). It is intentionally rough — a planning aid, not a promise.

## Changing the model

If you add a `FindingKind`, add a weight to `KIND_WEIGHTS` (otherwise it defaults to 1.0). Keep
weights proportional to real remediation cost, and update this table and
[detection-engine.md](detection-engine.md) together.
