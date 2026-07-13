"""Incremental scan cache keyed by project fingerprint."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from deadcode.core.models import Finding, FindingKind


class ScanCache:
    """Disk cache for per-plugin findings."""

    def __init__(self, root: Path, cache_dir: str = ".deadcode_cache") -> None:
        self.root = root.resolve()
        self.dir = (self.root / cache_dir).resolve()
        self._fingerprint: str | None = None

    def ensure(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        gitignore = self.dir / ".gitignore"
        if not gitignore.exists():
            gitignore.write_text("*\n", encoding="utf-8")

    def fingerprint(self, files: list[Path]) -> str:
        if self._fingerprint is not None:
            return self._fingerprint
        h = hashlib.sha256()
        h.update(b"deadcode-detective-v2-content\n")
        for path in sorted(files, key=lambda p: str(p)):
            try:
                st = path.stat()
            except OSError:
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
        self.ensure()
        fp = self.fingerprint(files)
        # Drop stale entries for this plugin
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
    h = hashlib.sha256()
    try:
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
    except OSError:
        return ""
    return h.hexdigest()
