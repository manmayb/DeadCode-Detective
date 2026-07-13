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
    """Merged configuration for a scan."""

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
        merged = Config(
            ignore=list(self.ignore),
            jobs=self.jobs,
            cache=self.cache,
            cache_dir=self.cache_dir,
            fail_on_findings=self.fail_on_findings,
        )
        if ignore:
            merged.ignore.extend(ignore)
        # de-dupe preserve order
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
    """gitignore-ish match for a relative POSIX path."""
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
