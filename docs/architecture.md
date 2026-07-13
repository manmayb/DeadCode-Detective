# Architecture

> How DeadCode Detective is structured and how a scan flows end to end.

## Contents

- [Overview](#overview)
- [Design goals](#design-goals)
- [Component map](#component-map)
- [Scan lifecycle](#scan-lifecycle)
- [Repository discovery](#repository-discovery)
- [Plugin manager](#plugin-manager)
- [Parser pipeline](#parser-pipeline)
- [Cache lifecycle](#cache-lifecycle)
- [Result finalization](#result-finalization)
- [Report generation](#report-generation)
- [Fixer workflow](#fixer-workflow)
- [GitHub Action flow](#github-action-flow)
- [VS Code extension interaction](#vs-code-extension-interaction)

## Overview

DeadCode Detective is a **static** analyzer. It never imports or executes the target
project. It reads files from disk, builds lightweight in-memory models, runs a fixed set of
detector plugins, aggregates their findings, computes a health/risk summary, and renders a
report. An optional conservative fixer can delete whole unused files.

```mermaid
flowchart LR
  subgraph inputs
    FS[Repo files]
    CFG[.deadcodeignore / pyproject / CLI flags]
  end

  subgraph core
    P[Project.discover]
    S[Scanner]
    C[(ScanCache)]
    H[Health + Risk]
  end

  subgraph plugins
    PY[python: AST]
    JS[react: JS/TS regex]
    AS[assets: corpus]
    EV[env]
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

## Design goals

| Goal | How it shows up |
|---|---|
| **Breadth over depth** | One CLI covering Python, JS/TS, assets, env — see [ADR-0006](adr/0006-repository-first-analysis.md) |
| **Tiny footprint** | Only `typer` + `rich` at runtime — see [ADR-0005](adr/0005-minimal-dependencies.md) |
| **Static & safe** | No import/exec of target code — see [ADR-0001](adr/0001-python-ast-over-runtime-inspection.md) |
| **Extensible** | Uniform `Plugin` contract — see [ADR-0003](adr/0003-plugin-architecture.md) |
| **Conservative fixes** | Whole-file deletion only — see [ADR-0004](adr/0004-conservative-auto-fix.md) |

## Component map

| Component | Module | Responsibility |
|---|---|---|
| CLI | `deadcode/cli/main.py` | Parse flags, orchestrate scan/report/fix, set exit code |
| Config | `deadcode/core/config.py` | Merge ignore rules + settings from files and CLI |
| Project | `deadcode/core/project.py` | Walk repo, index files by suffix, apply ignores |
| Scanner | `deadcode/core/scanner.py` | Run plugins (serial/parallel), aggregate findings |
| PluginManager | `deadcode/core/plugin_manager.py` | Instantiate builtin plugins in fixed order |
| Plugins | `deadcode/plugins/*` | Detect unused code/assets/env |
| Parsers | `deadcode/parsers/*` | Python AST + JS/TS regex extraction |
| Cache | `deadcode/core/cache.py` | Per-plugin content-fingerprint cache |
| Models | `deadcode/core/models.py` | `Finding`, `ScanResult`, `ScanStats` |
| Health | `deadcode/core/health.py` | 0–100 score, grade, deductions |
| Fixer | `deadcode/core/fixer.py` | Safe whole-file deletion |
| Reporters | `deadcode/reporters/*` | terminal / json / markdown / html / github |

See [project-structure.md](project-structure.md) for the full tree.

## Scan lifecycle

```mermaid
sequenceDiagram
    participant CLI as cli/main.py
    participant Cfg as load_full_config
    participant Sc as Scanner
    participant Pr as Project
    participant Ca as ScanCache
    participant Pl as Plugins
    participant Rp as Reporter

    CLI->>Cfg: load .deadcodeignore + pyproject
    CLI->>Sc: Scanner(root, config, jobs, use_cache)
    CLI->>Sc: scan()
    Sc->>Pr: Project.discover(root, ignore)
    Pr-->>Sc: indexed files
    loop each plugin (serial or parallel)
        Sc->>Ca: get_plugin(name, files)
        alt cache hit
            Ca-->>Sc: cached findings
        else miss
            Sc->>Pl: plugin.scan(project)
            Pl-->>Sc: findings
            Sc->>Ca: set_plugin(name, files, findings)
        end
    end
    Sc->>Sc: finalize (risk + health)
    Sc-->>CLI: ScanResult
    CLI->>Rp: render + write
    CLI->>CLI: exit 1 if findings & fail_on_findings
```

## Repository discovery

`Project.discover(root, ignore=...)` walks the tree with `os.walk` and builds:

- `files`: every non-ignored file path
- `_by_suffix`: a suffix → paths index so plugins can request `.py`, `.tsx`, etc. in O(1)

Directories in `DEFAULT_IGNORE_DIRS` (`.git`, `node_modules`, `.venv`, `__pycache__`,
`dist`, `build`, `.deadcode_cache`, …) are pruned during the walk so their subtrees are never
visited. `DEFAULT_IGNORE_GLOBS` drop lockfiles and minified bundles. User ignore patterns are
matched with a gitignore-ish matcher (`path_matches`) against both the relative path and the
basename. Details in [configuration.md](configuration.md).

## Plugin manager

`load_builtin_plugins()` returns plugins in a **fixed order**:

```text
python → react → assets → env
```

Ordering matters for deterministic output and because it reflects increasing reliance on
heuristics (AST first, cross-file text corpus last). See
[plugin-system.md](plugin-system.md) and [ADR-0003](adr/0003-plugin-architecture.md).

```mermaid
flowchart TD
    PM[PluginManager] --> PY[PythonPlugin]
    PM --> RE[ReactPlugin]
    PM --> AS[AssetsPlugin]
    PM --> EV[EnvPlugin]
    PY --> F[list of Finding]
    RE --> F
    AS --> F
    EV --> F
```

## Parser pipeline

Two parsers feed the plugins:

- **Python** (`parsers/python_parser.py`): real `ast` walk producing a `ModuleInfo`
  (imports, functions, classes, routes, `name_refs`).
- **JS/TS** (`parsers/js_parser.py`): regex extraction of imports/exports producing a
  `JsModuleInfo`. No TypeScript compiler.

See [parser-design.md](parser-design.md) and
[ADR-0002](adr/0002-regex-js-parser.md).

## Cache lifecycle

The `ScanCache` stores per-plugin findings keyed by a **content** fingerprint
(`SHA-256` of `relpath + size + file content hash`). Because it does not use `mtime`, a fresh
CI checkout still hits the cache if `.deadcode_cache/` is persisted.

```mermaid
flowchart TD
    A[Scanner._run_plugin] --> B{use_cache?}
    B -- no --> S[plugin.scan]
    B -- yes --> C[fingerprint files]
    C --> D{plugin JSON matches fingerprint?}
    D -- hit --> E[return cached findings]
    D -- miss --> S
    S --> W[write plugin-<fp>.json]
    W --> R[return findings]
```

Full details and invalidation rules: [caching.md](caching.md).

## Result finalization

`ScanResult.finalize()` computes:

1. **Risk band** from finding count and removable LOC (`NONE/LOW/MEDIUM/HIGH`).
2. **Cleanup estimate** (`~2 min × findings`, with per-band floors).
3. **Health score** via `compute_health()` (0–100 + grade + deductions).

See [health-score.md](health-score.md).

## Report generation

`write_report(result, fmt, path=None)` dispatches to a reporter. Terminal output uses `rich`;
all others return strings. The GitHub reporter additionally emits `::warning` workflow
annotations. See [reporters.md](reporters.md).

```mermaid
flowchart LR
    RS[ScanResult] --> D{fmt}
    D -->|terminal| T[render_terminal]
    D -->|json| J[render_json]
    D -->|markdown| M[render_markdown]
    D -->|html| H[render_html]
    D -->|github| G[render_github]
    T & J & M & H & G --> O[stdout or --output file]
```

## Fixer workflow

`apply_safe_fixes(result, dry_run=...)` deletes only whole files of
`SAFE_FILE_KINDS`. Symbol-level findings (functions, classes, routes, env keys) are always
skipped. Paths that escape the project root are refused. See [auto-fix.md](auto-fix.md).

## GitHub Action flow

The composite action installs the package, runs `deadcode scan --github`, extracts the
finding count and health score, writes a step summary, and posts/updates a sticky PR comment.
See [github-action.md](github-action.md).

## VS Code extension interaction

The extension shells out to the CLI with `--json`, parses stdout, and maps findings to a
`DiagnosticCollection`. It depends on the CLI being on `PATH`. See
[vscode-extension.md](vscode-extension.md).
