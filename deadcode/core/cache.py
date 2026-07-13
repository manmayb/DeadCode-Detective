"""Incremental scan cache keyed by project fingerprint."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from deadcode.core.models import Finding, FindingKind


class ScanCache:
    """Disk cache mapping a project fingerprint to per-plugin findings.

    Each plugin's results are stored as a JSON file under ``.deadcode_cache/``.
    The cache key is a single project-wide **content** fingerprint, so any file
    change invalidates every plugin on the next run — a deliberate
    simplicity/correctness trade-off (see docs/caching.md).

    Attributes:
        root: Absolute repository root.
        dir: Absolute cache directory (``root / cache_dir``).
    """

    def __init__(self, root: Path, cache_dir: str = ".deadcode_cache") -> None:
        """Initialize the cache handle (does not touch disk yet).

        Args:
            root: Repository root the cache belongs to.
            cache_dir: Directory name for cache files, relative to ``root``.
        """
        self.root = root.resolve()
        self.dir = (self.root / cache_dir).resolve()
        # Fingerprint is expensive (hashes every file), so compute it once per
        # ScanCache instance and memoize.
        self._fingerprint: str | None = None

    def ensure(self) -> None:
        """Create the cache directory and self-ignore it from version control."""
        self.dir.mkdir(parents=True, exist_ok=True)
        # Write a '*' .gitignore so cache artifacts are never accidentally committed.
        gitignore = self.dir / ".gitignore"
        if not gitignore.exists():
            gitignore.write_text("*\n", encoding="utf-8")

    def fingerprint(self, files: list[Path]) -> str:
        """Compute (and memoize) the content fingerprint for ``files``.

        The digest combines each file's relative path, size, and a SHA-256 of its
        contents. Content hashing (rather than ``mtime``) is what makes the cache
        survive ``git checkout``/``clone``, which rewrite modification times.

        Args:
            files: All files being scanned (order-independent; sorted internally).

        Returns:
            A hex SHA-256 digest identifying this exact project state.
        """
        if self._fingerprint is not None:
            return self._fingerprint
        h = hashlib.sha256()
        # Version prefix: bumping it invalidates every previously written entry
        # when the fingerprint algorithm changes.
        h.update(b"deadcode-detective-v2-content\n")
        for path in sorted(files, key=lambda p: str(p)):
            try:
                st = path.stat()
            except OSError:
                # A file that vanished between discovery and hashing simply drops
                # out of the fingerprint rather than crashing the scan.
                continue
            rel = str(path.relative_to(self.root)).replace("\\", "/")
            h.update(rel.encode())
            h.update(b"\0")
            h.update(str(st.st_size).encode())
            h.update(b"\0")
            h.update(_file_digest(path).encode())
            h.update(b"\n")
        self._fingerprint = h.hexdigest()
        return self._fingerprint

    def get_plugin(self, plugin_name: str, files: list[Path]) -> list[Finding] | None:
        """Return cached findings for a plugin, or ``None`` on any miss.

        A miss is any of: no file, unreadable/corrupt JSON, or a
        fingerprint/plugin mismatch (stale entry).

        Args:
            plugin_name: The plugin whose findings to load.
            files: The current scan file set (used to compute the fingerprint).

        Returns:
            The cached findings if fresh, otherwise ``None``.
        """
        fp = self.fingerprint(files)
        path = self.dir / f"{plugin_name}-{fp[:16]}.json"
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if data.get("fingerprint") != fp or data.get("plugin") != plugin_name:
            return None
        return [_finding_from_dict(item) for item in data.get("findings", [])]

    def set_plugin(
        self,
        plugin_name: str,
        files: list[Path],
        findings: list[Finding],
    ) -> None:
        """Persist a plugin's findings keyed by the current fingerprint.

        Args:
            plugin_name: The plugin whose findings are being stored.
            files: The scan file set (used to compute the fingerprint).
            findings: The findings to serialize.
        """
        self.ensure()
        fp = self.fingerprint(files)
        # Remove this plugin's older fingerprinted files so the cache dir does not
        # accumulate one stale JSON per historical project state.
        for stale in self.dir.glob(f"{plugin_name}-*.json"):
            try:
                stale.unlink()
            except OSError:
                pass
        path = self.dir / f"{plugin_name}-{fp[:16]}.json"
        payload = {
            "fingerprint": fp,
            "plugin": plugin_name,
            "findings": [_finding_to_dict(f) for f in findings],
        }
        path.write_text(json.dumps(payload), encoding="utf-8")

    def clear(self) -> None:
        """Delete all cached findings, keeping the ``.gitignore`` marker."""
        if not self.dir.is_dir():
            return
        for path in self.dir.iterdir():
            if path.name == ".gitignore":
                continue
            try:
                if path.is_file():
                    path.unlink()
            except OSError:
                pass


def _finding_to_dict(finding: Finding) -> dict[str, Any]:
    return {
        "kind": finding.kind.value,
        "name": finding.name,
        "path": finding.path,
        "reason": finding.reason,
        "line": finding.line,
        "plugin": finding.plugin,
        "meta": finding.meta,
    }


def _finding_from_dict(data: dict[str, Any]) -> Finding:
    return Finding(
        kind=FindingKind(data["kind"]),
        name=data["name"],
        path=data["path"],
        reason=data["reason"],
        line=data.get("line"),
        plugin=data.get("plugin", ""),
        meta=data.get("meta") or {},
    )


def _file_digest(path: Path) -> str:
    """Return a SHA-256 hex digest of a file's bytes.

    Reads in 1 MiB chunks to bound memory on large files. Returns an empty string
    on I/O errors so an unreadable file degrades the fingerprint gracefully rather
    than aborting the scan.
    """
    h = hashlib.sha256()
    try:
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
    except OSError:
        return ""
    return h.hexdigest()
