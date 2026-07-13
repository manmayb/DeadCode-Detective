"""React / JS / TS dead-code detector: unused components and modules."""

from __future__ import annotations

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
    """Covers JavaScript, TypeScript, and React component graphs."""

    name = "react"

    def supported_extensions(self) -> list[str]:
        return list(JS_EXTENSIONS)

    def scan(self, project: Project) -> list[Finding]:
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

        findings: list[Finding] = []

        for mod in modules:
            rel = project.relative(mod.path)
            if _is_test_or_story(rel):
                continue
            if mod.is_entry_point:
                continue

            resolved = mod.path.resolve()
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
