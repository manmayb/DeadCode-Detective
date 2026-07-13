"""Project discovery and file indexing."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from deadcode.core.config import path_matches

DEFAULT_IGNORE_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "env",
        "node_modules",
        "__pycache__",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        ".nox",
        "dist",
        "build",
        "coverage",
        "htmlcov",
        ".deadcode_cache",
        ".idea",
        ".vscode",
        "eggs",
        "*.egg-info",
    }
)

DEFAULT_IGNORE_GLOBS = (
    "*.min.js",
    "*.min.css",
    "*.map",
    "*.lock",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
)


@dataclass
class Project:
    """Indexed view of a repository root."""

    root: Path
    files: list[Path] = field(default_factory=list)
    ignore_patterns: list[str] = field(default_factory=list)
    _by_suffix: dict[str, list[Path]] = field(default_factory=dict, repr=False)

    @classmethod
    def discover(
        cls,
        root: Path,
        *,
        ignore: list[str] | None = None,
    ) -> Project:
        root = root.resolve()
        project = cls(root=root, ignore_patterns=list(ignore or []))
        project._walk()
        return project

    def _ignored(self, rel: str, name: str) -> bool:
        for pattern in self.ignore_patterns:
            if path_matches(rel, pattern) or path_matches(name, pattern):
                return True
        return False

    def _should_skip_dir(self, path: Path) -> bool:
        name = path.name
        if name in DEFAULT_IGNORE_DIRS:
            return True
        if name.endswith(".egg-info"):
            return True
        rel = self._rel(path)
        return self._ignored(rel, name)

    def _should_skip_file(self, path: Path) -> bool:
        name = path.name
        for pattern in DEFAULT_IGNORE_GLOBS:
            if path.match(pattern) or name == pattern:
                return True
        rel = self._rel(path)
        return self._ignored(rel, name)

    def _rel(self, path: Path) -> str:
        try:
            return str(path.relative_to(self.root)).replace("\\", "/")
        except ValueError:
            return str(path).replace("\\", "/")

    def _walk(self) -> None:
        for dirpath_str, dirnames, filenames in os.walk(self.root):
            dirpath = Path(dirpath_str)
            dirnames[:] = [
                d for d in dirnames if not self._should_skip_dir(dirpath / d)
            ]
            for filename in filenames:
                path = dirpath / filename
                if self._should_skip_file(path):
                    continue
                if not path.is_file():
                    continue
                self.files.append(path)
                suffix = path.suffix.lower()
                self._by_suffix.setdefault(suffix, []).append(path)

    def files_with_extensions(self, extensions: list[str]) -> list[Path]:
        result: list[Path] = []
        for ext in extensions:
            key = ext if ext.startswith(".") else f".{ext}"
            result.extend(self._by_suffix.get(key.lower(), []))
        return sorted(set(result))

    def relative(self, path: Path) -> str:
        return self._rel(path)

    def read_text(self, path: Path) -> str | None:
        try:
            return path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

    def line_count(self, path: Path) -> int:
        text = self.read_text(path)
        if text is None:
            return 0
        return text.count("\n") + (1 if text and not text.endswith("\n") else 0)
