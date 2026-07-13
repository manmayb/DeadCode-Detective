# Parser design

> Two parsers, two philosophies: a real AST for Python, pragmatic regex for JS/TS.

## Python parser (`parsers/python_parser.py`)

Uses the standard-library `ast` module — no third-party parser. See
[ADR-0001](adr/0001-python-ast-over-runtime-inspection.md).

### Output: `ModuleInfo`

| Field | Meaning |
|---|---|
| `path`, `module_name` | file path and dotted module name |
| `imports` | resolved import strings (module + symbol forms) |
| `import_aliases` | local name → imported module |
| `functions`, `classes` | top-level `FunctionInfo` / `ClassInfo` (with line, decorators) |
| `routes` | `RouteInfo` for FastAPI-style decorators |
| `names_used` | every referenced name |
| `name_refs` | `Counter` of **load** references per name |
| `is_entry_point` | true for known entry files / app modules |
| `has_syntax_error` | true if `ast.parse` failed (module is skipped downstream) |

### How references are counted

`_PythonVisitor` walks the tree and increments `name_refs[name]` when a name is **loaded**
(`ast.Load`) — not when it is defined. This is what powers unused-symbol detection.

Important subtleties (all intentional):

- **Imports count as references.** `from x import foo` bumps `name_refs["foo"]`, so importing
  a symbol keeps it live.
- **Attribute access counts.** `obj.attr` bumps `name_refs["attr"]`, which is why methods used
  via `self.method()` are generally not flagged (and also a source of name-collision FNs).
- **Definitions do not count.** A `def foo` alone leaves `name_refs["foo"] == 0`.
- **Default args, annotations, and returns are visited.** `def main(cb=some_func)` counts
  `some_func`. This fixed a real false positive on Typer callbacks.

### Import resolution

`resolve_import_to_module()` maps an import string to a known `ModuleInfo` by trying the exact
dotted name, then progressively shorter parents, then relative-import resolution using the
importer's package. It is best-effort: unresolved imports simply do not create graph edges.

### FastAPI route detection

Route decorators (`@router.get(...)`, `@app.post(...)`, `websocket`, `on_event`, …) are
captured as `RouteInfo(method, path, handler, line, router_name)` where `router_name` is the
decorator's owner object. The [python plugin](detection-engine.md#python-plugin) then flags a
route as dead when its `router_name` is neither the local `FastAPI()` app nor an argument to
`include_router(...)` anywhere in the project.

### Limitations

- Symbol liveness is a **global name count**, not a call graph or scope-aware analysis.
- No cross-module attribute tracking; no dynamic import resolution.

---

## JS/TS parser (`parsers/js_parser.py`)

Pure regular expressions — no Babel, no `typescript`. See
[ADR-0002](adr/0002-regex-js-parser.md).

### Output: `JsModuleInfo`

| Field | Meaning |
|---|---|
| `path` | file path |
| `imports` | specifier strings from all import forms |
| `exports` | exported names |
| `is_component` | React-component heuristic |
| `is_entry_point` | known entry filename or `main`/`index` stem |
| `component_names` | capitalized export/assignment names |

### What the regexes capture

| Pattern | Example |
|---|---|
| `import … from '…'` / `export … from '…'` | `import X from './x'` |
| side-effect import | `import './styles.css'` |
| `require('…')` | `const x = require('./x')` |
| dynamic `import('…')` | `await import('./x')` |
| default/named function/class/const exports | `export function foo()` |
| React component assignments | `const Button = () => …` |

### Import resolution

`resolve_js_import()` handles **relative** specifiers and a single alias convention (`@/…`
mapped from the nearest `src`/`app`/`pages`/`components` root). It tries common extensions
(`.ts/.tsx/.js/.jsx/.mjs/.cjs`) and `index.*` files. Bare package specifiers
(`react`, `lodash`) are ignored (they live in `node_modules`).

### Known regex limitations

- No general `tsconfig` `paths` aliases beyond `@/`.
- Comments and strings that *look* like imports can be miscounted.
- No scope analysis; export usage is file-granular, not symbol-granular.
- Template-literal / computed import paths are invisible.

These are accepted trade-offs for a zero-toolchain, dependency-free parser. The upgrade path
(TS compiler API / tree-sitter) is tracked in [roadmap.md](roadmap.md).
