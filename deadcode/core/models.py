"""Shared data models for scan results and the project graph."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class FindingKind(str, Enum):
    """Enumerates every category of dead-code finding the tool can emit.

    Inherits from ``str`` so members serialize directly to their string value in
    JSON and can be compared against raw strings. The value is the stable public
    identifier used in reports, the JSON schema, and cache files, so existing
    members must not be renamed without a compatibility bump.
    """

    UNUSED_PYTHON_FILE = "unused_python_file"
    UNUSED_FUNCTION = "unused_function"
    UNUSED_CLASS = "unused_class"
    UNUSED_FASTAPI_ROUTE = "unused_fastapi_route"
    UNUSED_REACT_COMPONENT = "unused_react_component"
    UNUSED_JS_FILE = "unused_js_file"
    UNUSED_IMAGE = "unused_image"
    UNUSED_ENV_VAR = "unused_env_var"
    DUPLICATE_ENV_VAR = "duplicate_env_var"
    UNUSED_SQL_FILE = "unused_sql_file"
    UNUSED_CONFIG_FILE = "unused_config_file"


@dataclass(frozen=True)
class Finding:
    """A single dead-code result produced by a plugin.

    Findings are immutable (``frozen=True``) so they can be safely shared across
    threads during parallel scanning and de-duplicated in sets.

    Attributes:
        kind: The category of finding (drives weighting, labels, and safe-fix).
        name: Human-facing display name (e.g. ``"my_func()"`` or a relative path).
        path: Project-relative POSIX path the finding refers to.
        reason: Short human explanation of why it was flagged.
        line: 1-based line number when applicable, else ``None``.
        plugin: Name of the plugin that produced the finding.
        meta: Free-form extra data (e.g. HTTP method for routes).
    """

    kind: FindingKind
    name: str
    path: str
    reason: str
    line: int | None = None
    plugin: str = ""
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def location(self) -> str:
        """Return ``path:line`` when a line is known, otherwise just ``path``."""
        if self.line is not None:
            return f"{self.path}:{self.line}"
        return self.path


@dataclass
class ScanStats:
    """Aggregate per-kind counters plus a running removable-LOC total.

    Populated incrementally via :meth:`bump` as findings are added, and rendered
    verbatim in every report's summary table.
    """

    unused_python_files: int = 0
    unused_react_components: int = 0
    unused_js_files: int = 0
    unused_images: int = 0
    unused_functions: int = 0
    unused_classes: int = 0
    unused_fastapi_routes: int = 0
    unused_env_variables: int = 0
    duplicate_env_variables: int = 0
    unused_sql_files: int = 0
    unused_config_files: int = 0
    potential_loc_removed: int = 0

    def bump(self, kind: FindingKind, loc: int = 0) -> None:
        """Increment the counter for ``kind`` and add ``loc`` removable lines.

        Args:
            kind: The finding kind to count. Unknown kinds increment no counter
                but still contribute their (non-negative) ``loc``.
            loc: Estimated removable lines of code for this finding; negatives
                are clamped to 0.
        """
        mapping = {
            FindingKind.UNUSED_PYTHON_FILE: "unused_python_files",
            FindingKind.UNUSED_REACT_COMPONENT: "unused_react_components",
            FindingKind.UNUSED_JS_FILE: "unused_js_files",
            FindingKind.UNUSED_IMAGE: "unused_images",
            FindingKind.UNUSED_FUNCTION: "unused_functions",
            FindingKind.UNUSED_CLASS: "unused_classes",
            FindingKind.UNUSED_FASTAPI_ROUTE: "unused_fastapi_routes",
            FindingKind.UNUSED_ENV_VAR: "unused_env_variables",
            FindingKind.DUPLICATE_ENV_VAR: "duplicate_env_variables",
            FindingKind.UNUSED_SQL_FILE: "unused_sql_files",
            FindingKind.UNUSED_CONFIG_FILE: "unused_config_files",
        }
        attr = mapping.get(kind)
        if attr:
            setattr(self, attr, getattr(self, attr) + 1)
        self.potential_loc_removed += max(loc, 0)


@dataclass
class ScanResult:
    """The complete outcome of a scan: findings, stats, risk, and health.

    A ``ScanResult`` is assembled by the :class:`~deadcode.core.scanner.Scanner`
    (findings added via :meth:`add`) and then scored once via :meth:`finalize`.
    Reporters consume it read-only.

    Attributes:
        root: Absolute path of the scanned repository.
        findings: All findings in plugin-registration order.
        stats: Aggregate counters (see :class:`ScanStats`).
        risk_score: Coarse band — ``NONE`` / ``LOW`` / ``MEDIUM`` / ``HIGH``.
        estimated_cleanup_minutes: Rough remediation-time heuristic.
        plugins_run: Names of plugins that executed, in order.
        health_score: 0–100 score from :func:`~deadcode.core.health.compute_health`.
        health_grade: Letter grade (``A+`` … ``F``).
        health_label: Word label (``Excellent`` … ``Critical``).
        health_summary: One-line human summary.
    """

    root: Path
    findings: list[Finding] = field(default_factory=list)
    stats: ScanStats = field(default_factory=ScanStats)
    risk_score: str = "LOW"
    estimated_cleanup_minutes: int = 0
    plugins_run: list[str] = field(default_factory=list)
    health_score: int = 100
    health_grade: str = "A+"
    health_label: str = "Excellent"
    health_summary: str = ""

    def add(self, finding: Finding, loc: int = 0) -> None:
        """Append a finding and update the aggregate stats.

        Args:
            finding: The finding to record.
            loc: Estimated removable lines of code for this finding.
        """
        self.findings.append(finding)
        self.stats.bump(finding.kind, loc)

    def finalize(self, *, file_count: int | None = None) -> None:
        """Compute the risk band, cleanup estimate, and health score.

        Must be called once after all findings are added. Risk and cleanup are
        derived from the finding count and removable LOC; health is delegated to
        :func:`~deadcode.core.health.compute_health`.

        Args:
            file_count: Total files discovered, used to soften the health penalty
                for large repositories. ``None`` disables that softening.
        """
        total = len(self.findings)
        loc = self.stats.potential_loc_removed
        # Risk bands widen with both finding count and removable LOC so a few big
        # files and many tiny ones can both escalate severity.
        if total == 0:
            self.risk_score = "NONE"
            self.estimated_cleanup_minutes = 0
        elif total < 20 and loc < 500:
            self.risk_score = "LOW"
            self.estimated_cleanup_minutes = max(5, total * 2)
        elif total < 80 and loc < 3000:
            self.risk_score = "MEDIUM"
            self.estimated_cleanup_minutes = max(20, total * 2)
        else:
            self.risk_score = "HIGH"
            self.estimated_cleanup_minutes = max(45, total * 2)

        from deadcode.core.health import compute_health

        health = compute_health(self, file_count=file_count)
        self.health_score = health.score
        self.health_grade = health.grade
        self.health_label = health.label
        self.health_summary = health.summary
