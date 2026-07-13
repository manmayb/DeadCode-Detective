"""Repository health score (deterministic, 0–100)."""

from __future__ import annotations

from dataclasses import dataclass

from deadcode.core.models import FindingKind, ScanResult

# Per-finding penalty weights (higher = more debt). Tuned so whole-file debt
# dominates incidental noise — one unused Python file (4.0) costs 8x a duplicate
# env key (0.5). Keep proportional to real remediation cost; see docs/health-score.md.
KIND_WEIGHTS: dict[FindingKind, float] = {
    FindingKind.UNUSED_PYTHON_FILE: 4.0,
    FindingKind.UNUSED_JS_FILE: 3.5,
    FindingKind.UNUSED_REACT_COMPONENT: 3.5,
    FindingKind.UNUSED_SQL_FILE: 3.0,
    FindingKind.UNUSED_CONFIG_FILE: 2.0,
    FindingKind.UNUSED_IMAGE: 1.5,
    FindingKind.UNUSED_FUNCTION: 1.5,
    FindingKind.UNUSED_CLASS: 2.0,
    FindingKind.UNUSED_FASTAPI_ROUTE: 2.5,
    FindingKind.UNUSED_ENV_VAR: 1.0,
    FindingKind.DUPLICATE_ENV_VAR: 0.5,
}


@dataclass(frozen=True)
class HealthScore:
    """Immutable result of a health computation.

    Attributes:
        score: Final 0–100 score.
        grade: Letter grade (``A+`` … ``F``).
        label: Word label (``Excellent`` … ``Critical``).
        summary: One-line human summary.
        deductions: Per-kind penalty totals plus a ``loc_debt`` entry, surfaced in
            reports for transparency.
    """

    score: int  # 0–100
    grade: str  # A+ … F
    label: str  # Excellent / Good / Fair / Poor / Critical
    summary: str
    deductions: dict[str, float]

    def as_dict(self) -> dict:
        return {
            "score": self.score,
            "grade": self.grade,
            "label": self.label,
            "summary": self.summary,
            "deductions": self.deductions,
        }


def compute_health(result: ScanResult, *, file_count: int | None = None) -> HealthScore:
    """
    Score starts at 100 and drops with weighted findings and LOC debt.

    ``file_count`` (optional) softens the penalty for large repos so a few
    unused files in a 10k-file tree don't tank the score unfairly.
    """
    deductions: dict[str, float] = {}
    raw = 0.0

    for finding in result.findings:
        weight = KIND_WEIGHTS.get(finding.kind, 1.0)
        raw += weight
        key = finding.kind.value
        deductions[key] = deductions.get(key, 0.0) + weight

    loc = result.stats.potential_loc_removed
    # ~80 removable lines cost 1 point, capped at 25 so a single huge file cannot
    # dominate the score on its own.
    loc_penalty = min(25.0, loc / 80.0)
    if loc_penalty:
        deductions["loc_debt"] = round(loc_penalty, 2)
        raw += loc_penalty

    # Soften the penalty for large codebases: a handful of unused files in a
    # 10k-file monorepo should not tank the score. Never scale below 35%.
    scale = 1.0
    if file_count and file_count > 100:
        scale = max(0.35, 100 / file_count)

    penalty = raw * scale
    score = int(max(0, min(100, round(100 - penalty))))
    grade, label = _grade(score)

    total = len(result.findings)
    if total == 0:
        summary = "No dead-code findings — repository looks clean."
    else:
        summary = (
            f"{total} finding(s), ~{loc} LOC removable. "
            f"Health {score}/100 ({grade})."
        )

    return HealthScore(
        score=score,
        grade=grade,
        label=label,
        summary=summary,
        deductions={k: round(v, 2) for k, v in sorted(deductions.items())},
    )


def _grade(score: int) -> tuple[str, str]:
    """Map a 0–100 score to a ``(letter, label)`` pair."""
    if score >= 97:
        return "A+", "Excellent"
    if score >= 90:
        return "A", "Excellent"
    if score >= 80:
        return "B", "Good"
    if score >= 70:
        return "C", "Fair"
    if score >= 55:
        return "D", "Poor"
    return "F", "Critical"
