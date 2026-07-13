# DeadCode Detective Report

**Repository:** `/path/to/sample_project`

**Health Score:** 70/100 (C) — Fair

**Risk Score:** LOW

**Estimated Cleanup Time:** 28 minutes

## Summary

| Category | Count |
|----------|------:|
| Unused Python Files | 2 |
| Unused React Components | 1 |
| Unused JS/TS Files | 0 |
| Unused Functions | 2 |
| Unused Classes | 1 |
| Unused FastAPI Routes | 1 |
| Unused Images | 2 |
| Unused Env Variables | 2 |
| Duplicate Env Variables | 1 |
| Unused SQL Files | 1 |
| Unused Config Files | 1 |
| Potential LOC Removed | 18 |

## Findings

### Unused Python Files

- **app/dead_routes.py** — `app/dead_routes.py`
  - Reason: No module imports found.
- **app/old_helper.py** — `app/old_helper.py`
  - Reason: No module imports found.

### Unused Functions

- **orphan()** — `app/old_helper.py:4`
  - Reason: No references found.
- **unused_fn()** — `app/services.py:5`
  - Reason: No references found.

### Unused Classes

- **OldManager** — `app/services.py:13`
  - Reason: No references found.

### Unused FastAPI Routes

- **GET "/old" → old_endpoint()** — `app/dead_routes.py:7`
  - Reason: Router 'orphan_router' does not appear to be mounted via include_router().

### Unused React Components

- **OldButton** — `frontend/OldButton.tsx`
  - Reason: Never imported anywhere.

### Unused Images

- **banner2.jpg** — `public/banner2.jpg`
  - Reason: Never referenced in code, CSS, HTML, or Markdown.
- **logo_old.png** — `public/logo_old.png`
  - Reason: Never referenced in code, CSS, HTML, or Markdown.

### Unused SQL Files

- **queries/legacy.sql** — `queries/legacy.sql`
  - Reason: Never imported or executed from project sources.

### Unused Config Files

- **config_old.json** — `config_old.json`
  - Reason: Never loaded or referenced anywhere.

### Unused Env Variables

- **DATABASE_HOST** — `.env:3`
  - Reason: Defined in env file but never read via getenv/environ/process.env/import.meta.env.
- **UNUSED_SECRET** — `.env:4`
  - Reason: Defined in env file but never read via getenv/environ/process.env/import.meta.env.

### Duplicate Env Variables

- **DATABASE_HOST ≈ DB_HOST** — `.env:3`
  - Reason: Potential duplicate environment variables: 'DATABASE_HOST' and 'DB_HOST'.
