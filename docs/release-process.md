# Release process

> Versioning strategy and the checklist to cut a release.

## Versioning

DeadCode Detective follows [Semantic Versioning](https://semver.org/): `MAJOR.MINOR.PATCH`.

- **MAJOR** — incompatible public API / CLI changes.
- **MINOR** — backward-compatible features.
- **PATCH** — backward-compatible fixes.

**While in `0.x` (Alpha):** the API is not yet stable. Minor bumps may contain breaking
changes. Always treat `deadcode/__init__.py::__version__`, the [CHANGELOG](../CHANGELOG.md),
and the docs as the source of truth for what a release contains.

The "public API" we try to preserve within a series:

- The `deadcode scan` CLI flags and exit-code semantics ([cli-reference.md](cli-reference.md)).
- The JSON report schema ([reporters.md](reporters.md#json)).
- The `Plugin` contract ([plugin-system.md](plugin-system.md)).

## Single source of version

The version lives in one place: `deadcode/__init__.py`:

```python
__version__ = "0.4.0"
```

`pyproject.toml` sets `version = "0.4.0"` for packaging; keep the two in sync when bumping.

## Release checklist

1. **Green baseline**
   ```bash
   pytest -q
   deadcode scan --ignore tests/fixtures/    # self-scan must be clean
   ```
2. **Bump the version** in `deadcode/__init__.py` and `pyproject.toml` (same value).
3. **Update the [CHANGELOG](../CHANGELOG.md)** — move items from *Unreleased* into a new,
   dated version section.
4. **Sync docs** — ensure any changed behavior is reflected in `docs/` (weights, flags, schema,
   defaults). If code and docs disagree, fix the docs.
5. **Build & verify the package** (optional but recommended):
   ```bash
   python -m build          # requires the 'build' package
   ```
6. **Tag**:
   ```bash
   git tag -a v0.4.0 -m "v0.4.0"
   git push origin v0.4.0
   ```
7. **Publish** (when PyPI publishing is set up — see [roadmap.md](roadmap.md)).
8. **VS Code extension** — bump `vscode-extension/package.json` if it changed; Marketplace
   publishing is not yet automated.

## Post-release

- Open a new *Unreleased* section in the CHANGELOG.
- Verify the GitHub Action still installs and runs against a sample repo.

## Notes

- No release automation exists yet; this is a manual checklist. Automating tag → build →
  publish is a roadmap item.
- Never publish artifacts containing secrets; the cache directory (`.deadcode_cache/`) is
  git-ignored and should never be packaged.
