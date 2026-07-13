"""Markdown report."""

from __future__ import annotations

from collections import defaultdict

from deadcode.core.models import FindingKind, ScanResult
from deadcode.reporters.terminal import KIND_LABELS


def render_markdown(result: ScanResult) -> str:
    """Render a scan result as a standalone Markdown document.

    Includes metadata, a full summary table, and findings grouped by kind. Suitable
    for archiving or pasting into issues.

    Args:
        result: The finalized scan result.

    Returns:
        Markdown text.
    """
    lines = [
        "# DeadCode Detective Report",
        "",
        f"**Repository:** `{result.root}`",
        "",
        f"**Health Score:** {result.health_score}/100 ({result.health_grade}) — {result.health_label}",
        "",
        f"**Risk Score:** {result.risk_score}",
        "",
        f"**Estimated Cleanup Time:** {result.estimated_cleanup_minutes} minutes",
        "",
        "## Summary",
        "",
        "| Category | Count |",
        "|----------|------:|",
        f"| Unused Python Files | {result.stats.unused_python_files} |",
        f"| Unused React Components | {result.stats.unused_react_components} |",
        f"| Unused JS/TS Files | {result.stats.unused_js_files} |",
        f"| Unused Functions | {result.stats.unused_functions} |",
        f"| Unused Classes | {result.stats.unused_classes} |",
        f"| Unused FastAPI Routes | {result.stats.unused_fastapi_routes} |",
        f"| Unused Images | {result.stats.unused_images} |",
        f"| Unused Env Variables | {result.stats.unused_env_variables} |",
        f"| Duplicate Env Variables | {result.stats.duplicate_env_variables} |",
        f"| Unused SQL Files | {result.stats.unused_sql_files} |",
        f"| Unused Config Files | {result.stats.unused_config_files} |",
        f"| Potential LOC Removed | {result.stats.potential_loc_removed} |",
        "",
    ]

    if not result.findings:
        lines.append("No dead code detected.")
        lines.append("")
        return "\n".join(lines)

    by_kind: dict[FindingKind, list] = defaultdict(list)
    for finding in result.findings:
        by_kind[finding.kind].append(finding)

    lines.append("## Findings")
    lines.append("")
    for kind, items in by_kind.items():
        label = KIND_LABELS.get(kind, kind.value)
        lines.append(f"### {label}")
        lines.append("")
        for finding in items:
            loc = finding.location
            lines.append(f"- **{finding.name}** — `{loc}`")
            lines.append(f"  - Reason: {finding.reason}")
        lines.append("")

    return "\n".join(lines)
