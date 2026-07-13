"""Load ignore rules and settings from config files."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ImportError:  # pragma: no cover
        tomllib = None  # type: ignore[assignment]


@dataclass
class Config:
    """Effective, merged configuration for a single scan.

    Values originate from ``.deadcodeignore``, the ``[tool.deadcode-detective]``
    table in ``pyproject.toml``, and CLI flags (CLI wins). See docs/configuration.md.

    Attributes:
        ignore: Ignore patterns (de-duplicated, order preserved).
        jobs: Worker count; ``0`` means auto-resolve.
        cache: Whether the incremental cache is enabled.
        cache_dir: Directory name for cache files.
        fail_on_findings: If true, the CLI exits 1 when findings exist.
    """

    ignore: list[str] = field(default_factory=list)
    jobs: int = 0  # 0 = auto
    cache: bool = True
    cache_dir: str = ".deadcode_cache"
    fail_on_findings: bool = True

    def merge_cli(
        self,
        *,
        ignore: list[str] | None = None,
        jobs: int | None = None,
        cache: bool | None = None,
        no_cache: bool = False,
        no_fail: bool = False,
    ) -> Config:
        """Return a new ``Config`` with CLI overrides applied.

        The receiver is left unmodified. Precedence rules: ``no_cache`` beats an
        explicit ``cache`` value, and ``no_fail`` forces ``fail_on_findings`` off.

        Args:
            ignore: Extra ignore patterns appended before de-duplication.
            jobs: Worker count override (``None`` keeps existing).
            cache: Explicit cache toggle (``None`` keeps existing).
            no_cache: If true, force the cache off regardless of ``cache``.
            no_fail: If true, force ``fail_on_findings`` off.

        Returns:
            A new merged ``Config``.
        """
        merged = Config(
            ignore=list(self.ignore),
            jobs=self.jobs,
            cache=self.cache,
            cache_dir=self.cache_dir,
            fail_on_findings=self.fail_on_findings,
        )
        if ignore:
            merged.ignore.extend(ignore)
        # De-duplicate while preserving first-seen order so merged ignore lists
        # from multiple sources stay stable and readable.
        seen: set[str] = set()
        unique: list[str] = []
        for item in merged.ignore:
            if item not in seen:
                seen.add(item)
                unique.append(item)
        merged.ignore = unique
        if jobs is not None:
            merged.jobs = jobs
        if no_cache:
            merged.cache = False
        elif cache is not None:
            merged.cache = cache
        if no_fail:
            merged.fail_on_findings = False
        return merged


def load_config(root: Path) -> Config:
    """Load ``.deadcodeignore`` and ``[tool.deadcode-detective]`` from pyproject.toml."""
    config = Config()
    config.ignore.extend(_load_deadcodeignore(root / ".deadcodeignore"))
    config.ignore.extend(_load_pyproject(root / "pyproject.toml"))
    return config


def _load_deadcodeignore(path: Path) -> list[str]:
    if not path.is_file():
        return []
    patterns: list[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        patterns.append(stripped)
    return patterns


def _load_pyproject(path: Path) -> list[str]:
    if tomllib is None or not path.is_file():
        return []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    tool = data.get("tool") or {}
    section = tool.get("deadcode-detective") or tool.get("deadcode") or {}
    ignore = section.get("ignore") or []
    if isinstance(ignore, str):
        return [ignore]
    if isinstance(ignore, list):
        return [str(x) for x in ignore]
    return []


def load_full_config(root: Path) -> Config:
    """Load ignore patterns plus jobs/cache settings from pyproject.toml."""
    config = load_config(root)
    if tomllib is None:
        return config
    path = root / "pyproject.toml"
    if not path.is_file():
        return config
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return config
    tool = data.get("tool") or {}
    section = tool.get("deadcode-detective") or tool.get("deadcode") or {}
    if "jobs" in section:
        try:
            config.jobs = int(section["jobs"])
        except (TypeError, ValueError):
            pass
    if "cache" in section:
        config.cache = bool(section["cache"])
    if "cache_dir" in section:
        config.cache_dir = str(section["cache_dir"])
    if "fail_on_findings" in section:
        config.fail_on_findings = bool(section["fail_on_findings"])
    return config


def path_matches(rel: str, pattern: str) -> bool:
    """Return whether a relative POSIX path matches a gitignore-ish pattern.

    Supports the subset of gitignore semantics the tool relies on: trailing-slash
    directory subtrees, leading-slash root anchoring, ``**`` globs, path/basename
    globbing, and bare-name segment matching. See docs/configuration.md for the
    full table.

    Args:
        rel: Project-relative path (``/`` or ``\\`` separators accepted).
        pattern: A single ignore pattern.

    Returns:
        ``True`` if the path should be considered a match for the pattern.
    """
    from fnmatch import fnmatch

    rel = rel.replace("\\", "/").lstrip("./")
    pattern = pattern.replace("\\", "/").strip()
    if not pattern:
        return False

    # Directory rule: "tests/" matches tests and anything under it
    if pattern.endswith("/"):
        prefix = pattern.rstrip("/")
        return rel == prefix or rel.startswith(prefix + "/")

    # Leading slash = root-anchored
    if pattern.startswith("/"):
        pattern = pattern[1:]
        return fnmatch(rel, pattern) or rel == pattern

    # Match against full path and basename
    if fnmatch(rel, pattern) or fnmatch(rel.split("/")[-1], pattern):
        return True
    # Also allow "**/pattern"
    if "**" in pattern:
        return fnmatch(rel, pattern)
    # Prefix directory without trailing slash
    if "/" in pattern.rstrip("/"):
        return fnmatch(rel, pattern) or rel.startswith(pattern.rstrip("/") + "/")
    # Bare name matches any path segment
    parts = rel.split("/")
    return any(fnmatch(part, pattern) for part in parts) or fnmatch(rel, f"**/{pattern}")
