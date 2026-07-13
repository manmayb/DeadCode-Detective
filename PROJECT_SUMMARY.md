# DeadCode Detective — Technical Summary for Senior Review

**Version:** 0.4.0 (Alpha) · **License:** MIT · **Repo:** [manmayb/DeadCode-Detective](https://github.com/manmayb/DeadCode-Detective)

---

## 1. What we are building

**DeadCode Detective** is a language-aware **static dead-code analyzer**. It finds code and assets that appear unused so teams can shrink repos, cut review noise, and quantify cleanup risk.

It is explicitly **not**:

- an AI / LLM product
- a linter (style / correctness)
- a formatter

**Problem it targets:** modern monorepos accumulate unused Python modules, React components, FastAPI routers, images, SQL, env keys, and orphaned configs. Existing tools are usually language-siloed (`vulture`, `ts-prune`, `knip`) or don’t cover assets/env. This project aims for **one CLI + CI + editor** surface across those domains.

**Current maturity:** Alpha (`Development Status :: 3 - Alpha`). Packaging and surface area look productized (CLI, Action, VS Code), but analysis depth is still heuristic in places (especially JS/TS).

### 1a. Competitor comparison

The differentiation claim above is breadth across domains in one CLI. Depth per language is weaker than the specialists.

| Feature | DeadCode Detective | vulture | ts-prune | knip |
|---|---|---|---|---|
| Python support | Yes (stdlib AST) | Yes (AST) | No | No |
| JS/TS support | Yes (regex heuristic) | No | Yes (TS exports) | Yes (TS-aware) |
| Assets / env support | Yes (images/SQL/config + env keys) | No | No | Partial (unused files/deps; not env keys) |
| CI integration | Yes (composite Action + sticky PR comments) | Exit code (no official Action) | Exit code | Yes (CLI/CI exit codes) |
| Editor integration | VS Code extension (dev install) | No | No | Unconfirmed |
| Health score + grade | Yes (0–100 + letter) | No | No | No |

Rows marked `Unconfirmed` were not verified against upstream docs in this pass.

---

## 2. Product surface (v0.4)

| Capability | Status |
|---|---|
| Unused Python files / functions / classes | Yes |
| Dead FastAPI routes (unmounted routers) | Yes |
| Unused React / JS / TS components & modules | Yes |
| Unused images, SQL, orphaned JSON/YAML | Yes |
| Unused + duplicate env vars | Yes |
| Ignore rules (`.deadcodeignore`, `pyproject.toml`, CLI) | Yes |
| Incremental disk cache + parallel plugins | Yes |
| Repo **Health Score** (0–100 + letter grade) | Yes |
| Safe `--fix` (whole unused files only) | Yes |
| Reports: terminal, JSON, Markdown, HTML, GitHub Actions | Yes |
| Composite GitHub Action + sticky PR comments | Yes |
| VS Code diagnostics extension | Yes (dev install) |

---

## 3. Tech stack

### Core CLI (Python)

| Layer | Choice |
|---|---|
| Language | Python **≥ 3.10** |
| Packaging | **Hatchling** (`pyproject.toml`) |
| CLI | **Typer** |
| Terminal UX | **Rich** |
| Config | TOML via stdlib `tomllib` / `tomli` on 3.10 |
| Python analysis | stdlib **`ast`** |
| JS/TS analysis | **regex-based** parser (no Babel/TS compiler) |
| Concurrency | `ThreadPoolExecutor` (plugin-level parallelism) |
| Tests | **pytest** (+ optional `pytest-cov`) |
| Lint (declared) | **Ruff** config present |

**Runtime deps are intentionally tiny:** `typer`, `rich`, (`tomli` on &lt;3.11). No tree-sitter, no LSP, no network calls at scan time.

> **Concurrency caveat:** `ThreadPoolExecutor` only helps the I/O-bound part of a scan (file reads). The CPU-bound work (AST walks, regex matching) is serialized by Python's GIL, so extra `--jobs` yield little speedup on parse-heavy repos.

### Integrations

| Surface | Stack |
|---|---|
| GitHub Action | Composite action: `setup-python`, `pip install`, CLI `--github`, `actions/github-script` for PR comments |
| CI | Matrix Python **3.10 / 3.12**, `pytest` |
| VS Code | Plain JS extension (`extension.js`); shells out to `deadcode scan --json` |

---

## 4. Architecture

Pipeline:

```
CLI (Typer)
  → Config merge (.deadcodeignore + pyproject + flags)
  → Project.discover (walk + ignore)
  → Scanner
       → PluginManager (builtin plugins)
       → optional ScanCache (per-plugin, fingerprint)
       → parallel or serial plugin.scan(Project)
  → ScanResult.finalize (risk + health)
  → Reporter(s)
  → optional Safe Fixer
```

### Package layout

```
deadcode/
  cli/main.py          # `deadcode scan` entry
  core/
    project.py         # repo indexing
    scanner.py         # orchestration
    plugin.py          # Plugin ABC
    plugin_manager.py  # builtin registry
    models.py          # Finding / ScanResult / stats
    config.py          # ignore + settings
    cache.py           # incremental cache
    health.py          # 0–100 score
    fixer.py           # safe file deletion
  parsers/
    python_parser.py   # AST → ModuleInfo
    js_parser.py       # regex → JsModuleInfo
  plugins/
    python/            # files, symbols, FastAPI routes
    react/             # JS/TS/React unused modules
    assets/            # images, SQL, configs
    env/               # unused + duplicate env keys
  reporters/           # terminal / json / md / html / github
vscode-extension/      # diagnostics UI
.github/actions/...    # reusable composite action
```

### Key abstractions

1. **`Project`** — indexed file list, suffix index, ignore-aware walk (skips `.git`, `node_modules`, venvs, caches, etc.).
2. **`Plugin`** — contract: `supported_extensions()` + `scan(project) → list[Finding]`.
3. **`Finding`** — typed enum (`FindingKind`) + path/line/reason/plugin/meta.
4. **`Scanner`** — runs plugins (default up to `min(plugin_count, cpu, 4)` workers), merges findings, estimates removable LOC, computes health.
5. **`ScanCache`** — SHA-256 fingerprint of `(relpath, size, content hash)`; stores per-plugin JSON under `.deadcode_cache/`.

Builtin plugins (fixed order): **python → react → assets → env**.

### Architecture diagram

```mermaid
flowchart LR
  subgraph inputs
    FS[Repo files]
    CFG[.deadcodeignore / pyproject / CLI]
  end

  subgraph core
    P[Project.discover]
    S[Scanner]
    C[(ScanCache)]
    H[Health + Risk]
  end

  subgraph plugins
    PY[Python + AST]
    JS[React/JS regex]
    AS[Assets corpus]
    EV[Env]
  end

  subgraph outputs
    R[Reporters]
    F[Safe Fixer]
    GHA[GitHub Action]
    VSC[VS Code]
  end

  FS --> P
  CFG --> S
  P --> S
  S --> PY & JS & AS & EV
  S <--> C
  PY & JS & AS & EV --> H
  H --> R
  R --> GHA & VSC
  H --> F
```

---

## 5. Detection design (per plugin)

### Python (`PythonPlugin` + AST parser)

- Builds module graph from imports; marks unused modules with no importers (entry points like `main.py`, `app.py`, `wsgi.py`, etc. are live).
- Unused **functions/classes** via global name-ref counts (not full call-graph / attribute-aware analysis).
- Allowlists: `main`/`create_app`/pytest hooks, `Config`/`Settings`/`BaseModel`, dunder methods, fixtures, route handlers.
- **FastAPI:** finds route decorators; flags routes whose router is not mounted via `include_router(...)` / not the local `FastAPI()` app.

**Strength:** real AST, FastAPI-aware.

**Limitation:** name-based refs → false positives on dynamic imports, string imports, `__all__` re-exports, framework magic, methods only used via `self.` / polymorphism.

### React / JS / TS (`ReactPlugin` + regex parser)

- Extracts `import` / `export … from` / `require` / dynamic `import()`.
- Resolves relative specs against project files; unused non-entry modules reported as component or JS file.
- Skips tests/stories; treats `main.tsx`, `App.tsx`, Next/Vite configs as entry points.

**Strength:** zero JS toolchain dependency.

**Limitation:** no TypeScript AST, no path aliases (`@/…`), weak on barrel files, CSS/asset side-effect imports, Next.js app-router conventions, etc. This is the highest-risk accuracy area for seniors to challenge.

### Assets

- Builds a text **reference corpus** from many source extensions; flags images/SQL/JSON/YAML with no string path/name hit.
- Live-by-convention configs (`package.json`, `tsconfig*`, compose files, `.github`, …).

**Limitation:** substring matching → false positives/negatives on generated refs, CDN URLs, hashed filenames, binary-only references.

### Env

- Parses `.env*` definitions; scans sources for `os.getenv` / `os.environ` / `process.env` / `import.meta.env` / `env("KEY")`.
- Duplicate detection via normalized keys + prefix aliases (`DATABASE_` ↔ `DB_`).

**Limitation:** misses dynamic keys, pydantic field auto-env mapping without string literals, secrets managers.

---

## 6. Health score & risk model

- Starts at **100**; subtracts weighted findings + capped LOC debt; softens penalty for large repos (`file_count > 100`).
- Letter grades: A+ … F with labels Excellent → Critical.
- Separate coarse **risk** band: NONE / LOW / MEDIUM / HIGH from finding count + removable LOC.
- Cleanup time estimate: heuristic `~2 min × findings` with floors.

Weights favor whole-file debt (unused Python/JS files) over env duplicates. Top penalty weights (per finding, from `deadcode/core/health.py` `KIND_WEIGHTS`):

| Finding kind | Weight |
|---|---|
| Unused Python file | 4.0 |
| Unused JS file / React component | 3.5 |
| Unused SQL file | 3.0 |
| Unused FastAPI route | 2.5 |
| Unused class / config file | 2.0 |
| Unused function / image | 1.5 |
| Unused env var | 1.0 |
| Duplicate env var | 0.5 |

So a single unused Python file (4.0) costs 8× a duplicate env key (0.5). LOC debt adds `min(25, LOC/80)`; large repos (`file_count > 100`) scale the total penalty down toward a 0.35 floor.

---

## 7. Safe auto-fix

`--fix` / `--dry-run` only deletes **entire unused files** of kinds:

`unused_python_file`, `unused_react_component`, `unused_js_file`, `unused_image`, `unused_sql_file`, `unused_config_file`.

Never rewrites functions, classes, routes, or env files. Path escape outside project root is refused. Cache is disabled when applying real deletes.

This is the right safety posture for Alpha; findings should still be treated as **candidates**, not ground truth.

---

## 8. Configuration & UX

**Ignore sources (merged):** `.deadcodeignore`, `[tool.deadcode-detective]` in `pyproject.toml`, `--ignore`.

**Config knobs:** `ignore`, `jobs`, `cache`, `cache_dir`, `fail_on_findings`.

**CLI highlights:** `--json` / `--markdown` / `--html` / `--github`, `--jobs`, `--no-cache`, `--clear-cache`, `--no-fail`, `--fix` / `--dry-run`.

Default: **exit 1** if findings exist (CI-friendly) unless `--no-fail`.

### Example usage

```bash
pip install -e .
deadcode scan
deadcode scan --verbose
deadcode scan --json
deadcode scan --github
deadcode scan --ignore tests/
deadcode scan --jobs 4
deadcode scan --fix --dry-run
deadcode scan --fix
deadcode scan --no-fail
```

### Config example

`.deadcodeignore`:

```
tests/
migrations/
```

`pyproject.toml`:

```toml
[tool.deadcode-detective]
ignore = ["tests/", "migrations/"]
jobs = 4
cache = true
```

---

## 9. Delivery channels

1. **CLI** — primary interface (`deadcode` console script).
2. **GitHub Action** — installs from workspace, runs `--github`, writes step summary, sticky PR comment via marker `<!-- deadcode-detective-report -->`, outputs `findings` + `health-score`.
3. **VS Code** — runs CLI JSON, maps findings to `DiagnosticCollection`; optional scan-on-save. Depends on CLI on `PATH` (not bundled).

### GitHub Action usage

```yaml
- uses: ./.github/actions/deadcode-detective
  with:
    path: "."
    args: "--ignore tests/"
    comment-on-pr: "true"
```

---

## 10. Testing & quality gates

- Fixture: `tests/fixtures/sample_project` (mixed Python FastAPI + React + assets + `.env`).
- Suites cover discovery, Python parser, end-to-end scan kinds, ignore/cache/parallel, health, fixer safety.
- CI: pytest on 3.10 and 3.12.
- Coverage: **75%** line coverage (`pytest --cov=deadcode`, 35 tests). Weakest spots are the reporters (terminal/markdown/html) and `cli/main.py`, which are lightly tested.
- Self-scan workflow exists with `--ignore tests/fixtures/`; it now runs without `--no-fail`.
- **Self-scan is zero-finding clean.** Run against this repo it currently reports 0 findings, Health **100/100 (A+)**, risk NONE.

Approx. **~3.5k LOC** Python in package + tests (compact for the feature set).

### Local development

```bash
uv pip install -e ".[dev]"
pytest
```

---

## 11. Suggested review focus for seniors

### Design wins

- Clear plugin boundary; easy to add languages.
- Minimal deps; fast install / CI-friendly.
- Conservative fixer and exit-code semantics.
- Multi-channel packaging early (CLI + Action + editor).
- Strict self-scan now passes clean against the repo (0 findings, Health 100/100).

### Risks / gaps to discuss

1. **JS/TS accuracy** — regex vs real parser / path aliases / framework conventions.
2. **Python symbol liveness** — name-count vs import-graph / call-graph / reachability from entries.
3. **False-positive cost in CI** — default fail-on-findings may be noisy until ignore rules mature.
4. **Cache persistence still matters in CI** — the fingerprint is now content-based (`relpath`, size, content hash), so fresh checkouts no longer invalidate on `mtime_ns`; runners still need `.deadcode_cache/` persisted (e.g. `actions/cache`) to get cross-run reuse.
5. **GIL limits `--jobs` speedup** — `ThreadPoolExecutor` parallelizes plugins but the CPU-bound AST/regex work shares the GIL; more workers mainly help I/O (file reads), not parse time.
6. **No plugin API for third parties yet** — builtins only via `PluginManager`.
7. **Alpha maturity** — treat docs/version as source of truth for release readiness.
8. **VS Code** — not published; requires local CLI; no Language Server.

### Open product questions

- Target users: Python-heavy FastAPI shops vs full-stack monorepos?
- Compete with `knip`/`vulture` or position as cross-cutting “repo hygiene score”?
- Roadmap for TypeScript compiler API / tree-sitter, SARIF, baseline/suppressions?

---

## 12. One-line pitch

**DeadCode Detective is a lightweight, plugin-based static scanner that scores and reports unused Python, JS/React, assets, and env debt—with safe file deletion and first-class CI/editor hooks—intentionally trading deep language semantics for breadth and a tiny dependency footprint.**
