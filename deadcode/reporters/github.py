"""GitHub Action / PR comment friendly Markdown report."""

from __future__ import annotations

from collections import defaultdict

from deadcode.core.models import FindingKind, ScanResult
from deadcode.reporters.terminal import KIND_LABELS


def render_github(result: ScanResult) -> str:
    """Render GitHub-flavored Markdown with workflow annotations.

    Begins with the sticky-comment marker so the Action can update one comment in
    place, and emits ``::warning file=…,line=…`` lines so findings surface inline
    on the PR "Files changed" view (the Action also greps these to count findings).
    Each finding kind is capped at 50 entries to keep comments readable.

    Args:
        result: The finalized scan result.

    Returns:
        Markdown text including workflow-command annotations.
    """
    lines = [
        "## DeadCode Detective",
        "",
        "<!-- deadcode-detective-report -->",
        "",
        f"**Repository:** `{result.root.name}`  ",
        f"**Health:** `{result.health_score}/100` ({result.health_grade}) — {result.health_label}  ",
        f"**Risk:** `{result.risk_score}`  ",
        f"**Findings:** {len(result.findings)}  ",
        f"**Estimated cleanup:** {result.estimated_cleanup_minutes} minutes",
        "",
        f"> {result.health_summary}",
        "",
        "| Category | Count |",
        "|----------|------:|",
        f"| Python files | {result.stats.unused_python_files} |",
        f"| React components | {result.stats.unused_react_components} |",
        f"| Functions | {result.stats.unused_functions} |",
        f"| Classes | {result.stats.unused_classes} |",
        f"| FastAPI routes | {result.stats.unused_fastapi_routes} |",
        f"| Images | {result.stats.unused_images} |",
        f"| Env variables | {result.stats.unused_env_variables} |",
        f"| SQL files | {result.stats.unused_sql_files} |",
        f"| Config files | {result.stats.unused_config_files} |",
        "",
    ]

    if not result.findings:
        lines.append("> No dead code detected.")
        lines.append("")
        return "\n".join(lines)

    by_kind: dict[FindingKind, list] = defaultdict(list)
    for finding in result.findings:
        by_kind[finding.kind].append(finding)

    lines.append("### Findings")
    lines.append("")
    for kind, items in by_kind.items():
        label = KIND_LABELS.get(kind, kind.value)
        lines.append(f"<details><summary><strong>{label}</strong> ({len(items)})</summary>")
        lines.append("")
        for finding in items[:50]:
            loc = finding.location
            lines.append(f"- `{loc}` — **{finding.name}** — {finding.reason}")
            # GitHub workflow annotation (picked up in Actions logs)
            file_path = finding.path
            line_no = finding.line or 1
            msg = f"{finding.name}: {finding.reason}".replace("%", "%25").replace(
                "\n", "%0A"
            )
            lines.append(f"::warning file={file_path},line={line_no}::{msg}")
        if len(items) > 50:
            lines.append(f"- … and {len(items) - 50} more")
        lines.append("")
        lines.append("</details>")
        lines.append("")

    return "\n".join(lines)
