"""React / JS / TS dead-code detector: unused components and modules."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from deadcode.core.models import Finding, FindingKind
from deadcode.core.plugin import Plugin
from deadcode.core.project import Project
from deadcode.parsers.js_parser import (
    JsModuleInfo,
    parse_js_module,
    resolve_js_import,
)

JS_EXTENSIONS = [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"]


class ReactPlugin(Plugin):
    """Detects unused JavaScript/TypeScript/React modules via a regex parser.

    Resolves relative (and ``@/``) imports against project files; anything never
    imported and not an entry point is reported. This is the highest-risk plugin
    for accuracy — no TypeScript compiler, limited alias support
    (see docs/adr/0002-regex-js-parser.md).
    """

    name = "react"

    def supported_extensions(self) -> list[str]:
        """Return the JS/TS family extensions this plugin scans."""
        return list(JS_EXTENSIONS)

    def scan(self, project: Project) -> list[Finding]:
        """Report JS/TS/React modules that nothing imports.

        Builds the set of resolved import targets (plus ``package.json`` entry
        files), then flags non-entry, non-test modules absent from that set —
        as a React component when it looks like one, else a plain JS file.

        Args:
            project: Read-only indexed project.

        Returns:
            Unused React component and JS/TS file findings.
        """
        files = project.files_with_extensions(JS_EXTENSIONS)
        # Skip declaration files and config-only noise
        files = [
            f
            for f in files
            if not f.name.endswith(".d.ts")
            and f.name not in {"next-env.d.ts"}
        ]

        modules: list[JsModuleInfo] = []
        all_files: set[Path] = set(files)
        files_by_stem: dict[str, list[Path]] = defaultdict(list)

        for path in files:
            source = project.read_text(path)
            if source is None:
                continue
            info = parse_js_module(path, source)
            modules.append(info)
            files_by_stem[path.stem].append(path)

        imported_targets: set[Path] = set()
        for mod in modules:
            for spec in mod.imports:
                resolved = resolve_js_import(mod.path, spec, files_by_stem, all_files)
                if resolved is not None:
                    imported_targets.add(resolved.resolve())
        package_entrypoints = _package_declared_entrypoints(project, all_files)

        findings: list[Finding] = []

        for mod in modules:
            rel = project.relative(mod.path)
            if _is_test_or_story(rel):
                continue
            if mod.is_entry_point:
                continue

            resolved = mod.path.resolve()
            if resolved in package_entrypoints:
                continue
            if resolved in imported_targets:
                continue

            # index files under imported directories are covered via resolve
            if mod.path.name.startswith("index.") and mod.path.parent.resolve() in {
                p.parent.resolve() for p in imported_targets
            }:
                # parent folder import may resolve to index — already handled if resolved
                pass

            if mod.is_component or mod.path.suffix.lower() in {".tsx", ".jsx"}:
                name = (
                    mod.component_names[0]
                    if mod.component_names
                    else mod.path.stem
                )
                findings.append(
                    Finding(
                        kind=FindingKind.UNUSED_REACT_COMPONENT,
                        name=name,
                        path=rel,
                        reason="Never imported anywhere.",
                        plugin=self.name,
                    )
                )
            else:
                findings.append(
                    Finding(
                        kind=FindingKind.UNUSED_JS_FILE,
                        name=rel,
                        path=rel,
                        reason="Never imported anywhere.",
                        plugin=self.name,
                    )
                )

        return findings


def _is_test_or_story(rel: str) -> bool:
    parts = rel.replace("\\", "/").lower()
    if any(
        token in parts
        for token in (
            "/__tests__/",
            "/__mocks__/",
            "/tests/",
            ".test.",
            ".spec.",
            ".stories.",
            ".story.",
        )
    ):
        return True
    name = Path(rel).name.lower()
    return name.endswith(".test.ts") or name.endswith(".test.tsx") or name.endswith(".spec.ts")


def _package_declared_entrypoints(project: Project, all_files: set[Path]) -> set[Path]:
    """Resolve files referenced by ``package.json`` entry fields.

    Fields like ``main``/``module``/``exports`` name files loaded by a bundler or
    runtime rather than through an ``import`` statement, so they must be treated as
    live entry points. Without this, e.g. a VS Code extension's ``main`` file is a
    false positive.

    Args:
        project: The project (scanned for ``package.json`` files).
        all_files: Candidate files used to resolve the declared paths.

    Returns:
        Resolved absolute paths that should count as entry points.
    """
    entrypoints: set[Path] = set()
    for package_json in project.files:
        if package_json.name != "package.json":
            continue
        try:
            data = json.loads(project.read_text(package_json) or "{}")
        except json.JSONDecodeError:
            continue

        for value in _iter_package_entry_values(data):
            if not isinstance(value, str) or not value:
                continue
            if not value.startswith((".", "/")):
                value = f"./{value}"
            resolved = resolve_js_import(package_json, value, {}, all_files)
            if resolved is not None:
                entrypoints.add(resolved.resolve())
    return entrypoints


def _iter_package_entry_values(data: dict) -> list[str]:
    values: list[str] = []
    for key in ("main", "module", "browser", "types", "typings"):
        value = data.get(key)
        if isinstance(value, str):
            values.append(value)
        elif isinstance(value, dict):
            values.extend(v for v in value.values() if isinstance(v, str))

    exports = data.get("exports")
    if isinstance(exports, str):
        values.append(exports)
    elif isinstance(exports, dict):
        values.extend(_flatten_export_values(exports))
    return values


def _flatten_export_values(value: dict) -> list[str]:
    entries: list[str] = []
    for item in value.values():
        if isinstance(item, str):
            entries.append(item)
        elif isinstance(item, dict):
            entries.extend(_flatten_export_values(item))
    return entries
