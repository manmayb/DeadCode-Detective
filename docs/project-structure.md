# Project structure

> Where things live and why.

## Repository tree

```text
DeadCode-Detective/
├── deadcode/                 # Python package (the CLI + engine)
│   ├── __init__.py           # __version__
│   ├── cli/
│   │   └── main.py           # `deadcode scan` Typer app
│   ├── core/
│   │   ├── project.py        # repo discovery + suffix index
│   │   ├── scanner.py        # orchestration (serial/parallel)
│   │   ├── plugin.py         # Plugin ABC
│   │   ├── plugin_manager.py # builtin registry (fixed order)
│   │   ├── models.py         # Finding / ScanResult / ScanStats / FindingKind
│   │   ├── config.py         # ignore + settings merge, path_matches
│   │   ├── cache.py          # content-fingerprint disk cache
│   │   ├── health.py         # 0–100 score + grade
│   │   └── fixer.py          # safe whole-file deletion
│   ├── parsers/
│   │   ├── python_parser.py  # AST → ModuleInfo
│   │   └── js_parser.py      # regex → JsModuleInfo
│   ├── plugins/
│   │   ├── python/plugin.py  # files, functions, classes, FastAPI routes
│   │   ├── react/plugin.py   # JS/TS/React unused modules
│   │   ├── assets/plugin.py  # images, SQL, orphaned configs
│   │   └── env/plugin.py     # unused + duplicate env keys
│   └── reporters/
│       ├── __init__.py       # write_report dispatch
│       ├── terminal.py       # rich console + KIND_LABELS
│       ├── json_reporter.py  # render_json
│       ├── markdown.py       # render_markdown
│       ├── html.py           # render_html (self-contained)
│       └── github.py         # render_github (+ ::warning annotations)
├── vscode-extension/         # VS Code diagnostics UI (plain JS)
├── .github/
│   ├── actions/deadcode-detective/action.yml   # composite action
│   ├── workflows/ci.yml                         # tests (3.10 / 3.12)
│   ├── workflows/deadcode.yml                   # self-scan + PR comment
│   ├── ISSUE_TEMPLATE/                          # bug / feature / false-positive
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── DISCUSSION_TEMPLATE.md
├── docs/                     # this documentation set (source of truth)
├── examples/                 # configs, workflows, sample reports
├── scripts/                  # helper dev scripts
├── tests/                    # pytest suites + sample_project fixture
├── pyproject.toml            # packaging, deps, tool config
├── README.md                 # landing page
├── PROJECT_SUMMARY.md        # compact senior-review summary
├── CHANGELOG.md
├── CONTRIBUTING.md · CODE_OF_CONDUCT.md · SECURITY.md · SUPPORT.md · ROADMAP.md
└── LICENSE
```

## Layering

Dependencies flow one way. Lower layers never import higher ones.

```text
cli  →  core.scanner  →  core.{project,cache,plugin_manager,models,health}
                     →  plugins.*  →  parsers.*  →  core.{models,project}
reporters.*  →  core.models
fixer  →  core.models
```

- **`core.models`** is the shared vocabulary (`Finding`, `ScanResult`); almost everything
  depends on it, and it depends on nothing else in the package.
- **Plugins** depend on parsers and models but never on the scanner or reporters.
- **Reporters** depend only on models, so they can render any `ScanResult` in isolation.

## Where to make common changes

| Task | File(s) | Guide |
|---|---|---|
| Add a detector | `plugins/<name>/plugin.py` + `plugin_manager.py` | [plugin-system.md](plugin-system.md) |
| Add a report format | `reporters/<name>.py` + `reporters/__init__.py` | [reporters.md](reporters.md) |
| Add a finding type | `models.py` (`FindingKind`, `ScanStats`) + health weight | [health-score.md](health-score.md) |
| Change ignore behavior | `config.py` (`path_matches`) + `project.py` | [configuration.md](configuration.md) |
| Change caching | `cache.py` | [caching.md](caching.md) |
| Add a CLI flag | `cli/main.py` | [cli-reference.md](cli-reference.md) |
