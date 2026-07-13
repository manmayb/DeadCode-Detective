## DeadCode Detective

<!-- deadcode-detective-report -->

**Repository:** `sample_project`  
**Health:** `70/100` (C) — Fair  
**Risk:** `LOW`  
**Findings:** 14  
**Estimated cleanup:** 28 minutes

> 14 finding(s), ~18 LOC removable. Health 70/100 (C).

| Category | Count |
|----------|------:|
| Python files | 2 |
| React components | 1 |
| Functions | 2 |
| Classes | 1 |
| FastAPI routes | 1 |
| Images | 2 |
| Env variables | 2 |
| SQL files | 1 |
| Config files | 1 |

### Findings

<details><summary><strong>Unused Python Files</strong> (2)</summary>

- `app/dead_routes.py` — **app/dead_routes.py** — No module imports found.
::warning file=app/dead_routes.py,line=1::app/dead_routes.py: No module imports found.
- `app/old_helper.py` — **app/old_helper.py** — No module imports found.
::warning file=app/old_helper.py,line=1::app/old_helper.py: No module imports found.

</details>

<details><summary><strong>Unused Functions</strong> (2)</summary>

- `app/old_helper.py:4` — **orphan()** — No references found.
::warning file=app/old_helper.py,line=4::orphan(): No references found.
- `app/services.py:5` — **unused_fn()** — No references found.
::warning file=app/services.py,line=5::unused_fn(): No references found.

</details>

<details><summary><strong>Unused Classes</strong> (1)</summary>

- `app/services.py:13` — **OldManager** — No references found.
::warning file=app/services.py,line=13::OldManager: No references found.

</details>

<details><summary><strong>Unused FastAPI Routes</strong> (1)</summary>

- `app/dead_routes.py:7` — **GET "/old" → old_endpoint()** — Router 'orphan_router' does not appear to be mounted via include_router().
::warning file=app/dead_routes.py,line=7::GET "/old" → old_endpoint(): Router 'orphan_router' does not appear to be mounted via include_router().

</details>

<details><summary><strong>Unused React Components</strong> (1)</summary>

- `frontend/OldButton.tsx` — **OldButton** — Never imported anywhere.
::warning file=frontend/OldButton.tsx,line=1::OldButton: Never imported anywhere.

</details>

<details><summary><strong>Unused Images</strong> (2)</summary>

- `public/banner2.jpg` — **banner2.jpg** — Never referenced in code, CSS, HTML, or Markdown.
::warning file=public/banner2.jpg,line=1::banner2.jpg: Never referenced in code, CSS, HTML, or Markdown.
- `public/logo_old.png` — **logo_old.png** — Never referenced in code, CSS, HTML, or Markdown.
::warning file=public/logo_old.png,line=1::logo_old.png: Never referenced in code, CSS, HTML, or Markdown.

</details>

<details><summary><strong>Unused SQL Files</strong> (1)</summary>

- `queries/legacy.sql` — **queries/legacy.sql** — Never imported or executed from project sources.
::warning file=queries/legacy.sql,line=1::queries/legacy.sql: Never imported or executed from project sources.

</details>

<details><summary><strong>Unused Config Files</strong> (1)</summary>

- `config_old.json` — **config_old.json** — Never loaded or referenced anywhere.
::warning file=config_old.json,line=1::config_old.json: Never loaded or referenced anywhere.

</details>

<details><summary><strong>Unused Env Variables</strong> (2)</summary>

- `.env:3` — **DATABASE_HOST** — Defined in env file but never read via getenv/environ/process.env/import.meta.env.
::warning file=.env,line=3::DATABASE_HOST: Defined in env file but never read via getenv/environ/process.env/import.meta.env.
- `.env:4` — **UNUSED_SECRET** — Defined in env file but never read via getenv/environ/process.env/import.meta.env.
::warning file=.env,line=4::UNUSED_SECRET: Defined in env file but never read via getenv/environ/process.env/import.meta.env.

</details>

<details><summary><strong>Duplicate Env Variables</strong> (1)</summary>

- `.env:3` — **DATABASE_HOST ≈ DB_HOST** — Potential duplicate environment variables: 'DATABASE_HOST' and 'DB_HOST'.
::warning file=.env,line=3::DATABASE_HOST ≈ DB_HOST: Potential duplicate environment variables: 'DATABASE_HOST' and 'DB_HOST'.

</details>

