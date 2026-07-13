# Detection engine

> How findings are produced, per plugin, with honest confidence levels.

Every detector returns a list of [`Finding`](../deadcode/core/models.py) objects. A `Finding`
has a `kind` (`FindingKind`), a display `name`, a `path`, an optional `line`, a human `reason`,
the producing `plugin`, and free-form `meta`.

All detection is **static and heuristic**. Treat findings as **candidates**, not proof. See
[limitations.md](limitations.md) for the project-wide caveats.

## Finding kinds

| `FindingKind` | Plugin | Whole-file? |
|---|---|---|
| `unused_python_file` | python | yes (safe-fix) |
| `unused_function` | python | no |
| `unused_class` | python | no |
| `unused_fastapi_route` | python | no |
| `unused_react_component` | react | yes (safe-fix) |
| `unused_js_file` | react | yes (safe-fix) |
| `unused_image` | assets | yes (safe-fix) |
| `unused_sql_file` | assets | yes (safe-fix) |
| `unused_config_file` | assets | yes (safe-fix) |
| `unused_env_var` | env | no |
| `duplicate_env_var` | env | no |

"Whole-file" kinds are the only ones the [fixer](auto-fix.md) will delete.

---

## Python plugin

**Module:** `deadcode/plugins/python/plugin.py` · **Parser:** `python_parser.py`

**Purpose:** find unused Python modules, top-level functions/classes, and unmounted FastAPI
routes.

**Supported languages:** Python (`.py`), via the standard-library `ast` module.

### Algorithm

1. Parse every `.py` file into a `ModuleInfo` (imports, functions, classes, routes,
   `name_refs`).
2. Build an `imported_by` map by resolving each import to a known module.
3. Aggregate `name_refs` across all modules (a global name-reference count).
4. Collect `include_router(...)` targets and `FastAPI()` app variable names.
5. Emit findings:
   - **Unused file:** a non-entry module that nothing imports.
   - **Unused function/class:** a top-level definition whose name has 0 references anywhere.
   - **Dead route:** a route whose router is neither the app nor mounted via `include_router`.

### Heuristics & allowlists

- Entry points are always live: `__main__.py`, `main.py`, `app.py`, `wsgi.py`, `asgi.py`,
  `manage.py`, `conftest.py`, `setup.py`, plus modules that call `include_router`/`mount`.
- Always-live function names: `main`, `run`, `cli`, `create_app`, `handler`,
  `lambda_handler`, pytest/unittest hooks, etc.
- Always-live class names: `Config`, `Settings`, `Base`, `BaseModel`, `Meta`.
- Dunder methods, `@fixture`, and route-decorated functions are never reported.
- Test paths (`tests/`, `test_*.py`, `*_test.py`) are skipped for symbol findings.
- Importing a symbol counts as a reference; **default-argument, annotation, and return
  expressions are visited**, so wiring like Typer's `callback=my_func` is counted.

### Confidence

**Medium-high for files, medium for symbols.** File-level import graph is reliable; symbol
liveness is a global **name-count**, not a call graph.

### Common false positives

- Dynamic/string imports (`importlib.import_module("pkg.mod")`).
- Names only referenced via `__all__` re-exports or plugin registries.
- Methods used only through polymorphism / `getattr`.

### Common false negatives

- A symbol that shares a name with a used symbol elsewhere (name collision hides it).
- Routes on a router mounted dynamically.

---

## React / JS / TS plugin

**Module:** `deadcode/plugins/react/plugin.py` · **Parser:** `js_parser.py`

**Purpose:** find JS/TS/React modules that nothing imports.

**Supported languages:** `.ts`, `.tsx`, `.js`, `.jsx`, `.mjs`, `.cjs` (regex-based; **no**
TypeScript compiler).

### Algorithm

1. Parse each file for import specifiers (`import … from`, `require()`, dynamic `import()`,
   side-effect `import "x"`) and exports.
2. Resolve relative specifiers (and `@/…`) to project files.
3. Any non-entry, non-test module never resolved as an import target is reported — as a
   **React component** if it looks like one (`.tsx/.jsx` or React-ish exports), else as a
   **JS file**.

### Heuristics

- Entry points: `main.*`, `index.*`, `App.*`, `vite.config.*`, `next.config.*`,
  `webpack.config.js`, plus files referenced by `package.json` entry fields (`main`,
  `module`, `browser`, `types`, `exports`).
- `.d.ts` and `next-env.d.ts` are skipped.
- Tests/stories (`.test.`, `.spec.`, `.stories.`, `__tests__/`, `__mocks__/`) are skipped.

### Confidence

**Low-medium.** This is the highest-risk plugin — see
[ADR-0002](adr/0002-regex-js-parser.md).

### Common false positives

- Path aliases beyond `@/` (e.g. `~/`, custom `tsconfig` `paths`).
- Barrel files, dynamic requires, framework file-based routing (Next.js app router).

### Common false negatives

- A file imported only via an alias the resolver understands but that is itself unused
  transitively (no reachability analysis from entry points).

---

## Assets plugin

**Module:** `deadcode/plugins/assets/plugin.py`

**Purpose:** find images, SQL files, and orphaned JSON/YAML configs never referenced anywhere.

**Supported inputs:** images (`.png .jpg .jpeg .gif .svg .webp .ico .bmp .avif`), `.sql`,
config (`.json .yaml .yml`).

### Algorithm

1. Build a **reference corpus**: concatenate the text of all source-ish files
   (`.py`, JS/TS, CSS, HTML, Markdown, TOML, shell, `.env*`, and more).
2. For each candidate asset, search the corpus for its basename / relative path / URL-ish
   variants (case-insensitive, with a length guard to avoid trivial-stem false hits).
3. Report assets with no match. Configs that are **live by convention** are exempt.

### Heuristics

- Live config names (`package.json`, `tsconfig.json`, `docker-compose.yml`, …), prefixes
  (`tsconfig.`, `.eslintrc`, …), and directories (`.github`, `.vscode`, …) are never reported.

### Confidence

**Low-medium** — pure substring matching.

### Common false positives / negatives

- **FP:** assets referenced only in binary blobs, or via computed/CDN URLs.
- **FN:** an asset whose name coincidentally appears in unrelated text.

---

## Env plugin

**Module:** `deadcode/plugins/env/plugin.py`

**Purpose:** find env keys defined in `.env*` files but never read, and likely duplicate keys.

### Algorithm

1. Parse `KEY=` / `export KEY=` definitions from `.env*` files.
2. Scan sources for usages: `os.getenv`, `os.environ[...]`/`.get`, `process.env.X`/`["X"]`,
   `import.meta.env.X`, `env("X")`/`env.str("X")`, and a pydantic-`Settings` heuristic.
3. Report defined-but-unused keys, and **duplicate** keys via normalized comparison
   (case/underscore-insensitive) plus prefix aliases (`DATABASE_` ↔ `DB_`, `REDIS_` ↔
   `CACHE_`, …).

### Heuristics

- Ambient keys (`PATH`, `HOME`, `CI`, `NODE_ENV`, `DEBUG`, …) are never reported.

### Confidence

**Medium** for unused keys, **low-medium** for duplicates (alias table is opinionated).

### Common false positives / negatives

- **FP:** keys consumed only via dynamic access (`process.env[name]`) or a secrets manager,
  or pydantic fields auto-mapped without a string literal.
- **FN:** a key used only in an unscanned file type.
