"""Lightweight JS/TS import and component extraction (regex-based)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

# import x from 'path'
# import { a, b as c } from "path"
# import * as x from 'path'
# const x = require('path')
# export { x } from './y'
# export { default as X } from './y'

_IMPORT_FROM = re.compile(
    r"""(?:import|export)\s+(?:type\s+)?(?:[\w*{}\s,]+)\s+from\s+['"]([^'"]+)['"]""",
    re.MULTILINE,
)
_IMPORT_SIDE_EFFECT = re.compile(
    r"""import\s+['"]([^'"]+)['"]""",
    re.MULTILINE,
)
_REQUIRE = re.compile(
    r"""require\s*\(\s*['"]([^'"]+)['"]\s*\)""",
    re.MULTILINE,
)
_DYNAMIC_IMPORT = re.compile(
    r"""import\s*\(\s*['"]([^'"]+)['"]\s*\)""",
    re.MULTILINE,
)
_EXPORT_DEFAULT_FUNC = re.compile(
    r"""export\s+default\s+(?:async\s+)?function\s+(\w+)""",
)
_EXPORT_DEFAULT_CLASS = re.compile(
    r"""export\s+default\s+class\s+(\w+)""",
)
_EXPORT_DEFAULT_NAME = re.compile(
    r"""export\s+default\s+(\w+)\s*;""",
)
_EXPORT_NAMED_FUNC = re.compile(
    r"""export\s+(?:async\s+)?function\s+(\w+)""",
)
_EXPORT_NAMED_CLASS = re.compile(
    r"""export\s+(?:abstract\s+)?class\s+(\w+)""",
)
_EXPORT_CONST = re.compile(
    r"""export\s+const\s+(\w+)\s*=""",
)
_REACT_COMPONENT_ASSIGN = re.compile(
    r"""(?:export\s+)?(?:const|function)\s+([A-Z]\w*)\s*(?:=\s*(?:\([^)]*\)|[A-Z]\w*)\s*=>|=\s*function|\()""",
)

ENTRY_POINT_FILES = frozenset(
    {
        "main.tsx",
        "main.ts",
        "main.jsx",
        "main.js",
        "index.tsx",
        "index.ts",
        "index.jsx",
        "index.js",
        "App.tsx",
        "App.jsx",
        "app.tsx",
        "app.jsx",
        "vite.config.ts",
        "vite.config.js",
        "next.config.js",
        "next.config.mjs",
        "next.config.ts",
        "webpack.config.js",
    }
)

COMPONENT_EXTENSIONS = {".tsx", ".jsx", ".ts", ".js"}


@dataclass
class JsModuleInfo:
    path: Path
    imports: list[str] = field(default_factory=list)
    exports: list[str] = field(default_factory=list)
    is_component: bool = False
    is_entry_point: bool = False
    component_names: list[str] = field(default_factory=list)


def extract_import_specifiers(source: str) -> list[str]:
    specs: list[str] = []
    for pattern in (_IMPORT_FROM, _IMPORT_SIDE_EFFECT, _REQUIRE, _DYNAMIC_IMPORT):
        specs.extend(pattern.findall(source))
    return specs


def extract_exports(source: str) -> list[str]:
    names: list[str] = []
    for pattern in (
        _EXPORT_DEFAULT_FUNC,
        _EXPORT_DEFAULT_CLASS,
        _EXPORT_DEFAULT_NAME,
        _EXPORT_NAMED_FUNC,
        _EXPORT_NAMED_CLASS,
        _EXPORT_CONST,
    ):
        names.extend(pattern.findall(source))
    return list(dict.fromkeys(names))


def looks_like_react_component(path: Path, source: str, exports: list[str]) -> bool:
    if path.suffix.lower() in {".tsx", ".jsx"}:
        return True
    if re.search(r"""from\s+['"]react['"]""", source) or "react" in source[:500].lower():
        for name in exports:
            if name and name[0].isupper():
                return True
        if _REACT_COMPONENT_ASSIGN.search(source):
            return True
    return False


def parse_js_module(path: Path, source: str) -> JsModuleInfo:
    """Parse one JS/TS file into a :class:`JsModuleInfo` via regex extraction.

    Detects imports/exports, whether the file looks like a React component, and
    whether it is an entry point (known filename, or a ``main``/``index`` stem).
    This is intentionally shallow — see docs/parser-design.md for the trade-offs.

    Args:
        path: Path of the source file.
        source: The file's text.

    Returns:
        A populated ``JsModuleInfo``.
    """
    imports = extract_import_specifiers(source)
    exports = extract_exports(source)
    component_names = [n for n in exports if n and n[0].isupper()]
    component_names.extend(
        m.group(1) for m in _REACT_COMPONENT_ASSIGN.finditer(source) if m.group(1)[0].isupper()
    )
    component_names = list(dict.fromkeys(component_names))

    is_entry = path.name in ENTRY_POINT_FILES
    # src/main.tsx style entry
    if path.stem in {"main", "index"} and path.suffix.lower() in COMPONENT_EXTENSIONS:
        is_entry = True

    return JsModuleInfo(
        path=path,
        imports=imports,
        exports=exports,
        is_component=looks_like_react_component(path, source, exports),
        is_entry_point=is_entry,
        component_names=component_names,
    )


def resolve_js_import(
    importer: Path,
    specifier: str,
    files_by_stem: dict[str, list[Path]],
    all_files: set[Path],
) -> Path | None:
    """Resolve a relative or alias-ish import to a project file."""
    if not specifier.startswith("."):
        # Bare specifiers (e.g. "react") resolve to node_modules, not project
        # files, so they are ignored. The one alias we understand is "@/…", which
        # we rebase onto the nearest conventional source root near the importer.
        if specifier.startswith("@/"):
            specifier = "./" + specifier[2:]
            # Resolve from project-ish roots near importer
            for root_name in ("src", "app", "pages", "components"):
                parts = importer.parts
                if root_name in parts:
                    idx = parts.index(root_name)
                    base = Path(*parts[: idx + 1])
                    return _resolve_relative(base / "dummy", "./" + specifier[2:], all_files)
        return None

    return _resolve_relative(importer, specifier, all_files)


def _resolve_relative(importer: Path, specifier: str, all_files: set[Path]) -> Path | None:
    base = (importer.parent / specifier).resolve()
    candidates = [
        base,
        Path(str(base) + ".ts"),
        Path(str(base) + ".tsx"),
        Path(str(base) + ".js"),
        Path(str(base) + ".jsx"),
        Path(str(base) + ".mjs"),
        Path(str(base) + ".cjs"),
        base / "index.ts",
        base / "index.tsx",
        base / "index.js",
        base / "index.jsx",
    ]
    # Also try without resolve for comparison against all_files keys
    for candidate in candidates:
        if candidate in all_files:
            return candidate
        # Match by resolved path
        for f in all_files:
            if f.resolve() == candidate.resolve():
                return f
    return None
