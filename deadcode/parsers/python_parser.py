"""Python AST helpers for imports, definitions, and references."""

from __future__ import annotations

import ast
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class FunctionInfo:
    name: str
    line: int
    is_method: bool = False
    is_private: bool = False
    decorators: list[str] = field(default_factory=list)


@dataclass
class ClassInfo:
    name: str
    line: int
    decorators: list[str] = field(default_factory=list)
    methods: list[FunctionInfo] = field(default_factory=list)


@dataclass
class RouteInfo:
    method: str
    path: str
    handler: str
    line: int
    router_name: str


@dataclass
class ModuleInfo:
    path: Path
    module_name: str
    imports: list[str] = field(default_factory=list)  # resolved module paths / dotted names
    import_aliases: dict[str, str] = field(default_factory=dict)  # local name -> module
    functions: list[FunctionInfo] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)
    routes: list[RouteInfo] = field(default_factory=list)
    names_used: set[str] = field(default_factory=set)
    name_refs: Counter[str] = field(default_factory=Counter)
    is_entry_point: bool = False
    has_syntax_error: bool = False


ENTRY_POINT_NAMES = frozenset(
    {
        "__main__.py",
        "main.py",
        "app.py",
        "wsgi.py",
        "asgi.py",
        "manage.py",
        "conftest.py",
        "setup.py",
    }
)

FASTAPI_ROUTE_DECORATORS = frozenset(
    {
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "options",
        "head",
        "trace",
        "api_route",
        "websocket",
        "route",
        "on_event",
    }
)


def module_name_from_path(root: Path, path: Path) -> str:
    """Derive a dotted module name from a file path relative to ``root``.

    ``pkg/sub/__init__.py`` becomes ``pkg.sub``; ``pkg/mod.py`` becomes
    ``pkg.mod``. Paths outside ``root`` fall back to their own parts.
    """
    try:
        rel = path.relative_to(root)
    except ValueError:
        rel = path
    parts = list(rel.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _decorator_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _decorator_name(node.func)
    return ""


def _decorator_owner(node: ast.expr) -> str | None:
    target = node.func if isinstance(node, ast.Call) else node
    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
        return target.value.id
    return None


def _call_path_arg(node: ast.Call) -> str | None:
    if node.args:
        arg = node.args[0]
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
    for kw in node.keywords:
        if kw.arg in {"path", "url"} and isinstance(kw.value, ast.Constant):
            if isinstance(kw.value.value, str):
                return kw.value.value
    return None


class _PythonVisitor(ast.NodeVisitor):
    """Walks a module AST to populate a :class:`ModuleInfo`.

    Records imports, top-level definitions, FastAPI-style routes, and — crucially —
    a ``name_refs`` counter incremented on every *load* of a name. That counter is
    what powers unused-symbol detection; definitions deliberately do not count as
    references to themselves.
    """

    def __init__(self, info: ModuleInfo) -> None:
        """Bind the visitor to the ``ModuleInfo`` it fills in."""
        self.info = info
        # Tracks class nesting so top-level defs are separated from methods.
        self._class_stack: list[str] = []

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.info.imports.append(alias.name)
            local = alias.asname or alias.name.split(".")[0]
            self.info.import_aliases[local] = alias.name
            self.info.names_used.add(local)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        module = node.module or ""
        if node.level:
            # Relative import — keep dots for later resolution
            module = ("." * node.level) + module
        for alias in node.names:
            if alias.name == "*":
                self.info.imports.append(module)
                continue
            full = f"{module}.{alias.name}" if module else alias.name
            self.info.imports.append(full if not module.startswith(".") else module)
            # Also record the package being imported from
            if module:
                self.info.imports.append(module.lstrip("."))
            local = alias.asname or alias.name
            self.info.import_aliases[local] = full
            self.info.names_used.add(local)
            # Importing a symbol counts as a reference to that symbol
            self.info.name_refs[alias.name] += 1
            if alias.asname:
                self.info.name_refs[alias.asname] += 1
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._handle_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._handle_function(node)

    def _handle_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        decorators = [_decorator_name(d) for d in node.decorator_list]
        is_method = bool(self._class_stack)
        func = FunctionInfo(
            name=node.name,
            line=node.lineno,
            is_method=is_method,
            is_private=node.name.startswith("_") and not node.name.startswith("__"),
            decorators=decorators,
        )
        if not is_method:
            self.info.functions.append(func)
            for dec in node.decorator_list:
                owner = _decorator_owner(dec)
                name = _decorator_name(dec)
                if owner and name in FASTAPI_ROUTE_DECORATORS and isinstance(dec, ast.Call):
                    route_path = _call_path_arg(dec) or ""
                    self.info.routes.append(
                        RouteInfo(
                            method=name.upper(),
                            path=route_path,
                            handler=node.name,
                            line=node.lineno,
                            router_name=owner,
                        )
                    )
        # Definitions are not references — only loads / imports count. But default
        # values, annotations, and return types can *reference* other symbols
        # (e.g. Typer's `callback=my_function`), so we visit them explicitly to
        # avoid flagging those referenced symbols as unused.
        prev = self._class_stack
        for default in [*node.args.defaults, *node.args.kw_defaults]:
            if default is not None:
                self.visit(default)
        for arg in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]:
            if arg.annotation is not None:
                self.visit(arg.annotation)
        if node.args.vararg and node.args.vararg.annotation is not None:
            self.visit(node.args.vararg.annotation)
        if node.args.kwarg and node.args.kwarg.annotation is not None:
            self.visit(node.args.kwarg.annotation)
        if node.returns is not None:
            self.visit(node.returns)

        # Visit body for name usage but don't collect nested defs as top-level
        if is_method:
            self.generic_visit(node)
        else:
            self._class_stack = prev
            for child in node.body:
                self.visit(child)
            for dec in node.decorator_list:
                self.visit(dec)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        decorators = [_decorator_name(d) for d in node.decorator_list]
        cls = ClassInfo(name=node.name, line=node.lineno, decorators=decorators)
        self.info.classes.append(cls)
        self._class_stack.append(node.name)
        for child in node.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                method = FunctionInfo(
                    name=child.name,
                    line=child.lineno,
                    is_method=True,
                    is_private=child.name.startswith("_"),
                    decorators=[_decorator_name(d) for d in child.decorator_list],
                )
                cls.methods.append(method)
            self.visit(child)
        self._class_stack.pop()

    def visit_Name(self, node: ast.Name) -> None:
        self.info.names_used.add(node.id)
        if isinstance(node.ctx, ast.Load):
            self.info.name_refs[node.id] += 1

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self.info.names_used.add(node.attr)
        if isinstance(node.ctx, ast.Load):
            self.info.name_refs[node.attr] += 1
        self.generic_visit(node)


def parse_python_module(root: Path, path: Path, source: str) -> ModuleInfo:
    """Parse one Python source file into a :class:`ModuleInfo`.

    A syntax error is captured as ``has_syntax_error=True`` on an otherwise empty
    model rather than raised, so one bad file never aborts a scan. Modules that
    create a FastAPI app or mount routers are marked as entry points.

    Args:
        root: Repository root (for computing the dotted module name).
        path: Path of the source file.
        source: The file's text.

    Returns:
        A populated ``ModuleInfo``.
    """
    info = ModuleInfo(
        path=path,
        module_name=module_name_from_path(root, path),
        is_entry_point=path.name in ENTRY_POINT_NAMES,
    )
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError:
        info.has_syntax_error = True
        return info

    _PythonVisitor(info).visit(tree)

    # Detect FastAPI/Starlette app creation as entry
    if "FastAPI" in info.names_used or "APIRouter" in info.names_used:
        if any(n in info.names_used for n in ("include_router", "mount")):
            info.is_entry_point = True
    if path.name in ENTRY_POINT_NAMES:
        info.is_entry_point = True

    return info


def resolve_import_to_module(
    importer: ModuleInfo,
    imported: str,
    modules_by_name: dict[str, ModuleInfo],
) -> ModuleInfo | None:
    """Best-effort resolve of an import string to a known module."""
    cleaned = imported.lstrip(".")
    if cleaned in modules_by_name:
        return modules_by_name[cleaned]

    # Try parent packages / strip trailing symbol
    parts = cleaned.split(".")
    for i in range(len(parts), 0, -1):
        candidate = ".".join(parts[:i])
        if candidate in modules_by_name:
            return modules_by_name[candidate]

    # Relative imports
    if imported.startswith("."):
        level = len(imported) - len(imported.lstrip("."))
        base_parts = importer.module_name.split(".")
        if importer.path.name != "__init__.py":
            base_parts = base_parts[:-1] if base_parts else []
        if level > len(base_parts):
            return None
        prefix = base_parts[: len(base_parts) - level + (0 if level else 0)]
        # level N means go up N packages from current package
        if importer.path.name == "__init__.py":
            up = base_parts[: len(base_parts) - level] if level else base_parts
        else:
            pkg = base_parts
            up = pkg[: len(pkg) - level] if level else pkg
        rest = imported.lstrip(".")
        candidate = ".".join([*up, rest] if rest else up)
        if candidate in modules_by_name:
            return modules_by_name[candidate]
        # Try as package __init__
        for i in range(len(candidate.split(".")), 0, -1):
            c = ".".join(candidate.split(".")[:i])
            if c in modules_by_name:
                return modules_by_name[c]

    return None
