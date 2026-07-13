# Plugin system

> The contract every detector implements, and how to add your own.

## The contract

All detectors subclass [`Plugin`](../deadcode/core/plugin.py):

```python
class Plugin(ABC):
    name: str = "base"

    @abstractmethod
    def supported_extensions(self) -> list[str]:
        """File extensions this plugin cares about (e.g. ['.py'])."""

    @abstractmethod
    def scan(self, project: Project) -> list[Finding]:
        """Analyze the project and return dead-code findings."""

    def report(self) -> str:
        """Optional human-readable plugin summary."""
        return self.name
```

- `name` must be **unique** and stable — it is used for cache filenames and
  `ScanResult.plugins_run`.
- `supported_extensions()` is currently **informational/documentational**; the scanner does
  not filter by it. Plugins query the `Project` for the extensions they want inside `scan()`.
- `scan()` must be **pure and side-effect-free** (no writes, no network). It receives an
  indexed `Project` and returns `Finding` objects.

## Builtin plugins and ordering

`load_builtin_plugins()` in [`plugin_manager.py`](../deadcode/core/plugin_manager.py) returns:

```text
PythonPlugin → ReactPlugin → AssetsPlugin → EnvPlugin
```

The order is deliberate and fixed:

- Output determinism: findings are grouped and rendered in this order.
- Trust gradient: AST-based (highest confidence) first, whole-repo text corpus (assets) and
  env heuristics last.

Rationale: [ADR-0003](adr/0003-plugin-architecture.md).

## Lifecycle

```mermaid
sequenceDiagram
    participant Sc as Scanner
    participant PM as PluginManager
    participant Pl as Plugin
    participant Ca as ScanCache

    Sc->>PM: all()
    PM-->>Sc: [python, react, assets, env]
    loop each plugin
        Sc->>Ca: get_plugin(plugin.name, files)
        alt cache hit
            Ca-->>Sc: findings (skip scan)
        else miss
            Sc->>Pl: scan(project)
            Pl-->>Sc: findings
            Sc->>Ca: set_plugin(plugin.name, files, findings)
        end
    end
```

## The `Project` API available to plugins

| Method / attr | Returns | Notes |
|---|---|---|
| `project.root` | `Path` | Absolute, resolved repo root |
| `project.files` | `list[Path]` | All non-ignored files |
| `project.files_with_extensions([...])` | `list[Path]` | Sorted, de-duplicated, via suffix index |
| `project.relative(path)` | `str` | POSIX relative path |
| `project.read_text(path)` | `str \| None` | UTF-8 with `errors="replace"`; `None` on `OSError` |
| `project.line_count(path)` | `int` | Used for removable-LOC estimates |

## Adding a new plugin

1. Create `deadcode/plugins/<name>/__init__.py` and `plugin.py`:

```python
from deadcode.core.models import Finding, FindingKind
from deadcode.core.plugin import Plugin
from deadcode.core.project import Project


class MyPlugin(Plugin):
    name = "my_plugin"

    def supported_extensions(self) -> list[str]:
        return [".myext"]

    def scan(self, project: Project) -> list[Finding]:
        findings: list[Finding] = []
        for path in project.files_with_extensions([".myext"]):
            text = project.read_text(path)
            if text is None:
                continue
            # ... your detection ...
        return findings
```

2. Register it in `load_builtin_plugins()` (choose the position intentionally — later = more
   heuristic).
3. If you introduce a new `FindingKind`, add it in `models.py`, map it in `ScanStats.bump`,
   add a label in `reporters/terminal.py` `KIND_LABELS`, and a weight in
   `health.py` `KIND_WEIGHTS`. If it is a whole-file kind that is safe to delete, add it to
   `SAFE_FILE_KINDS` in `fixer.py`.
4. Add tests against `tests/fixtures/sample_project` (or a `tmp_path` fixture).

See [development.md](development.md) for a debugging walkthrough.

## Thread safety

Plugins run under a `ThreadPoolExecutor` when `jobs > 1` and more than one plugin is present.
Each plugin instance handles exactly one `scan()` call per run and shares only the read-only
`Project`. Keep `scan()` free of shared mutable state. See [scanner.md](scanner.md) and
[performance.md](performance.md).

## Third-party plugins

There is **no external/entry-point plugin API yet** — only builtins registered in
`plugin_manager.py`. This is a known gap tracked in [roadmap.md](roadmap.md).
