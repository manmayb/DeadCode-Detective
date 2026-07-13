"""Python dead-code detector: files, functions, classes, FastAPI routes."""

from __future__ import annotations

import re
from collections import defaultdict

from deadcode.core.models import Finding, FindingKind
from deadcode.core.plugin import Plugin
from deadcode.core.project import Project
from deadcode.parsers.python_parser import (
    ModuleInfo,
    parse_python_module,
    resolve_import_to_module,
)

ALWAYS_LIVE_FUNCTIONS = frozenset(
    {
        "main",
        "run",
        "cli",
        "create_app",
        "get_application",
        "handler",
        "lambda_handler",
        "pytest_configure",
        "pytest_sessionstart",
        "setUp",
        "tearDown",
        "setUpClass",
        "tearDownClass",
        "asyncSetUp",
        "asyncTearDown",
    }
)

ALWAYS_LIVE_CLASSES = frozenset(
    {
        "Config",
        "Settings",
        "Base",
        "BaseModel",
        "Meta",
    }
)

ROUTE_DECORATORS = frozenset(
    {
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "api_route",
        "websocket",
        "route",
        "on_event",
        "options",
        "head",
    }
)

_INCLUDE_ROUTER = re.compile(r"include_router\s*\(\s*([A-Za-z_][\w\.]*)")
_FASTAPI_APP = re.compile(r"\b(\w+)\s*=\s*FastAPI\s*\(")


class PythonPlugin(Plugin):
    """Detects unused Python modules, functions, classes, and dead FastAPI routes.

    Uses the stdlib ``ast`` (never imports the target). File-level detection is a
    real import graph; symbol-level detection is a global name-reference count, so
    it is intentionally approximate (see docs/detection-engine.md#python-plugin).
    """

    name = "python"

    def supported_extensions(self) -> list[str]:
        """Return ``['.py']`` — the Python source extension."""
        return [".py"]

    def scan(self, project: Project) -> list[Finding]:
        """Parse all Python files and emit file/symbol/route findings.

        Builds an import graph and a project-wide name-reference count, then
        delegates to the three detectors. Modules with syntax errors are parsed
        into empty models and skipped by the detectors.

        Args:
            project: Read-only indexed project.

        Returns:
            All Python findings (unused files, functions, classes, dead routes).
        """
        py_files = project.files_with_extensions([".py"])
        modules: list[ModuleInfo] = []
        modules_by_name: dict[str, ModuleInfo] = {}

        for path in py_files:
            source = project.read_text(path)
            if source is None:
                continue
            info = parse_python_module(project.root, path, source)
            modules.append(info)
            if info.module_name:
                modules_by_name[info.module_name] = info

        imported_by: dict[str, set[str]] = defaultdict(set)
        name_refs: dict[str, int] = defaultdict(int)
        router_include_targets: set[str] = set()

        for mod in modules:
            for name, count in mod.name_refs.items():
                name_refs[name] += count

            for imp in mod.imports:
                target = resolve_import_to_module(mod, imp, modules_by_name)
                if target and target.module_name != mod.module_name:
                    imported_by[target.module_name].add(mod.module_name)

            source = project.read_text(mod.path) or ""
            for match in _INCLUDE_ROUTER.finditer(source):
                router_include_targets.add(match.group(1).split(".")[0])

        findings: list[Finding] = []
        findings.extend(self._unused_files(project, modules, imported_by, modules_by_name))
        findings.extend(self._unused_symbols(project, modules, name_refs))
        findings.extend(self._dead_routes(project, modules, router_include_targets))
        return findings

    def _unused_files(
        self,
        project: Project,
        modules: list[ModuleInfo],
        imported_by: dict[str, set[str]],
        modules_by_name: dict[str, ModuleInfo],
    ) -> list[Finding]:
        findings: list[Finding] = []
        for mod in modules:
            if mod.has_syntax_error or mod.is_entry_point:
                continue

            rel = project.relative(mod.path)
            if _is_test_path(rel):
                continue

            if mod.path.name == "__init__.py":
                pkg = mod.module_name
                if not pkg:
                    continue
                if imported_by.get(pkg) or any(
                    name.startswith(pkg + ".") and imported_by.get(name)
                    for name in modules_by_name
                ):
                    continue

            if imported_by.get(mod.module_name):
                continue

            findings.append(
                Finding(
                    kind=FindingKind.UNUSED_PYTHON_FILE,
                    name=rel,
                    path=rel,
                    reason="No module imports found.",
                    plugin=self.name,
                )
            )
        return findings

    def _unused_symbols(
        self,
        project: Project,
        modules: list[ModuleInfo],
        name_refs: dict[str, int],
    ) -> list[Finding]:
        findings: list[Finding] = []
        for mod in modules:
            if mod.has_syntax_error:
                continue
            rel = project.relative(mod.path)
            if _is_test_path(rel):
                continue

            for func in mod.functions:
                # Allowlist framework entry points, dunders, pytest fixtures, and
                # route handlers — these are "used" by machinery no static name
                # count can see, so counting them would be pure false positives.
                if func.name in ALWAYS_LIVE_FUNCTIONS:
                    continue
                if func.name.startswith("__") and func.name.endswith("__"):
                    continue
                if "fixture" in func.decorators:
                    continue
                if any(d in ROUTE_DECORATORS for d in func.decorators):
                    continue

                # 0 load-references anywhere in the project ⇒ candidate unused.
                if name_refs.get(func.name, 0) == 0:
                    findings.append(
                        Finding(
                            kind=FindingKind.UNUSED_FUNCTION,
                            name=f"{func.name}()",
                            path=rel,
                            line=func.line,
                            reason="No references found.",
                            plugin=self.name,
                        )
                    )

            for cls in mod.classes:
                if cls.name in ALWAYS_LIVE_CLASSES:
                    continue
                if cls.name.startswith("Test"):
                    continue
                if name_refs.get(cls.name, 0) == 0:
                    findings.append(
                        Finding(
                            kind=FindingKind.UNUSED_CLASS,
                            name=cls.name,
                            path=rel,
                            line=cls.line,
                            reason="No references found.",
                            plugin=self.name,
                        )
                    )
        return findings

    def _dead_routes(
        self,
        project: Project,
        modules: list[ModuleInfo],
        router_include_targets: set[str],
    ) -> list[Finding]:
        findings: list[Finding] = []
        for mod in modules:
            if not mod.routes:
                continue
            rel = project.relative(mod.path)
            source = project.read_text(mod.path) or ""
            app_names = {m.group(1) for m in _FASTAPI_APP.finditer(source)}
            is_app_module = bool(app_names) or mod.is_entry_point

            for route in mod.routes:
                # A route is "live" if its decorator owner is the local FastAPI
                # app, or a router that is mounted somewhere via include_router().
                # Anything else looks unreachable from the app graph.
                router = route.router_name
                if router in app_names:
                    continue
                if router in {"app", "application", "api"} and is_app_module:
                    continue
                if router in router_include_targets:
                    continue
                if is_app_module and router == "router":
                    # Local router on app module may still be included in same file
                    if router in router_include_targets:
                        continue
                if router not in router_include_targets and router not in app_names:
                    findings.append(
                        Finding(
                            kind=FindingKind.UNUSED_FASTAPI_ROUTE,
                            name=f'{route.method} "{route.path}" → {route.handler}()',
                            path=rel,
                            line=route.line,
                            reason=(
                                f"Router '{router}' does not appear to be mounted "
                                "via include_router()."
                            ),
                            plugin=self.name,
                            meta={"method": route.method, "route_path": route.path},
                        )
                    )
        return findings


def _is_test_path(rel: str) -> bool:
    parts = rel.replace("\\", "/").split("/")
    if any(p in {"tests", "test", "__tests__"} for p in parts):
        return True
    name = parts[-1] if parts else ""
    return name.startswith("test_") or name.endswith("_test.py")
