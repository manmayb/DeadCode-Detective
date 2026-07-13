"""Safe auto-fix: delete whole unused files only (no AST surgery)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from deadcode.core.models import Finding, FindingKind, ScanResult

# Only entire-file findings are safe to delete automatically.
SAFE_FILE_KINDS = frozenset(
    {
        FindingKind.UNUSED_PYTHON_FILE,
        FindingKind.UNUSED_REACT_COMPONENT,
        FindingKind.UNUSED_JS_FILE,
        FindingKind.UNUSED_IMAGE,
        FindingKind.UNUSED_SQL_FILE,
        FindingKind.UNUSED_CONFIG_FILE,
    }
)


@dataclass
class FixAction:
    """One file-level fix attempt (applied or skipped).

    Attributes:
        path: Project-relative path targeted.
        kind: Finding kind that triggered the action.
        deleted: True when the file was actually removed from disk.
        dry_run: True when this was a preview-only run.
        message: Human-readable outcome (refused, skipped, deleted, etc.).
    """

    path: str
    kind: FindingKind
    deleted: bool
    dry_run: bool
    message: str


@dataclass
class FixReport:
    """Aggregate result of :func:`apply_safe_fixes`.

    Attributes:
        actions: Per-path fix attempts (including dry-run previews).
        skipped: Symbol-level findings left untouched (never auto-deleted).
    """

    actions: list[FixAction] = field(default_factory=list)
    skipped: list[Finding] = field(default_factory=list)

    @property
    def deleted_count(self) -> int:
        """Count of actions that would delete or did delete a file."""
        return sum(1 for a in self.actions if a.deleted or a.dry_run)

    @property
    def applied_count(self) -> int:
        """Count of files actually deleted (not dry-run)."""
        return sum(1 for a in self.actions if a.deleted)


def safe_findings(result: ScanResult) -> list[Finding]:
    """Return findings eligible for safe whole-file deletion.

    De-duplicates by path, preferring ``*_file`` kinds over component kinds when
    both refer to the same path.

    Args:
        result: A completed scan result.

    Returns:
        At most one finding per path, all in :data:`SAFE_FILE_KINDS`.
    """
    # Prefer one action per path (component + file duplicate unlikely)
    by_path: dict[str, Finding] = {}
    for finding in result.findings:
        if finding.kind not in SAFE_FILE_KINDS:
            continue
        # Keep first; prefer unused_*_file over component if both exist
        existing = by_path.get(finding.path)
        if existing is None or finding.kind.value.endswith("_file"):
            by_path[finding.path] = finding
    return list(by_path.values())


def apply_safe_fixes(
    result: ScanResult,
    *,
    dry_run: bool = True,
    kinds: set[FindingKind] | None = None,
) -> FixReport:
    """Delete unused files on disk (whole files only).

    Symbol-level findings (functions, classes, routes, env keys) are never
    modified. Paths that escape ``result.root`` are refused. Missing files are
    skipped with a message rather than raising.

    Args:
        result: Scan whose findings may include deletable whole files.
        dry_run: When ``True`` (default), preview actions without unlinking.
        kinds: Optional subset of :data:`SAFE_FILE_KINDS` to allow.

    Returns:
        A :class:`FixReport` listing actions and symbol-level skips.
    """
    allowed = kinds or set(SAFE_FILE_KINDS)
    report = FixReport()
    seen_paths: set[str] = set()

    for finding in result.findings:
        if finding.kind not in allowed:
            if finding.kind not in SAFE_FILE_KINDS:
                report.skipped.append(finding)
            continue
        if finding.path in seen_paths:
            continue
        seen_paths.add(finding.path)

        target = (result.root / finding.path).resolve()
        try:
            target.relative_to(result.root.resolve())
        except ValueError:
            report.actions.append(
                FixAction(
                    path=finding.path,
                    kind=finding.kind,
                    deleted=False,
                    dry_run=dry_run,
                    message="Refused: path escapes project root.",
                )
            )
            continue

        if not target.is_file():
            report.actions.append(
                FixAction(
                    path=finding.path,
                    kind=finding.kind,
                    deleted=False,
                    dry_run=dry_run,
                    message="Skipped: file not found.",
                )
            )
            continue

        if dry_run:
            report.actions.append(
                FixAction(
                    path=finding.path,
                    kind=finding.kind,
                    deleted=False,
                    dry_run=True,
                    message="Would delete (dry-run).",
                )
            )
            continue

        try:
            target.unlink()
            report.actions.append(
                FixAction(
                    path=finding.path,
                    kind=finding.kind,
                    deleted=True,
                    dry_run=False,
                    message="Deleted.",
                )
            )
        except OSError as exc:
            report.actions.append(
                FixAction(
                    path=finding.path,
                    kind=finding.kind,
                    deleted=False,
                    dry_run=False,
                    message=f"Failed: {exc}",
                )
            )

    # Unique skipped (symbol-level) for reporting
    skipped_unique: list[Finding] = []
    seen_skip: set[tuple] = set()
    for finding in result.findings:
        if finding.kind in SAFE_FILE_KINDS:
            continue
        key = (finding.kind, finding.path, finding.name, finding.line)
        if key in seen_skip:
            continue
        seen_skip.add(key)
        skipped_unique.append(finding)
    report.skipped = skipped_unique
    return report
