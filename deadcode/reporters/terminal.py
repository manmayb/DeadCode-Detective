"""Rich terminal summary and detailed findings."""

from __future__ import annotations

from collections import defaultdict

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from deadcode.core.models import FindingKind, ScanResult

KIND_LABELS = {
    FindingKind.UNUSED_PYTHON_FILE: "Unused Python Files",
    FindingKind.UNUSED_REACT_COMPONENT: "Unused React Components",
    FindingKind.UNUSED_JS_FILE: "Unused JS/TS Files",
    FindingKind.UNUSED_FUNCTION: "Unused Functions",
    FindingKind.UNUSED_CLASS: "Unused Classes",
    FindingKind.UNUSED_FASTAPI_ROUTE: "Unused FastAPI Routes",
    FindingKind.UNUSED_IMAGE: "Unused Images",
    FindingKind.UNUSED_ENV_VAR: "Unused Env Variables",
    FindingKind.DUPLICATE_ENV_VAR: "Duplicate Env Variables",
    FindingKind.UNUSED_SQL_FILE: "Unused SQL Files",
    FindingKind.UNUSED_CONFIG_FILE: "Unused Config Files",
}


def render_terminal(result: ScanResult, *, verbose: bool = False) -> str:
    """Return plain-text capture of the terminal report (also prints via Console)."""
    console = Console(record=True, width=88)
    _print_report(console, result, verbose=verbose)
    return console.export_text()


def print_terminal(result: ScanResult, *, verbose: bool = False) -> None:
    """Print the rich report directly to the real terminal.

    Args:
        result: The finalized scan result.
        verbose: Show every finding and its reason instead of capping at 15/kind.
    """
    console = Console()
    _print_report(console, result, verbose=verbose)


def _print_report(console: Console, result: ScanResult, *, verbose: bool) -> None:
    title = Text()
    title.append("DeadCode Detective", style="bold cyan")
    console.print()
    console.print(Panel(title, expand=False))

    console.print()
    console.print(Text("Repository", style="bold"))
    console.print(f"  {result.root.name}/")
    console.print()
    console.print("─" * 26)

    stats_table = Table(show_header=False, box=None, padding=(0, 2))
    stats_table.add_column("label", style="dim")
    stats_table.add_column("value", style="bold")

    rows = [
        ("Unused Python Files", result.stats.unused_python_files),
        ("Unused React Components", result.stats.unused_react_components),
        ("Unused JS/TS Files", result.stats.unused_js_files),
        ("Unused Functions", result.stats.unused_functions),
        ("Unused Classes", result.stats.unused_classes),
        ("Unused FastAPI Routes", result.stats.unused_fastapi_routes),
        ("Unused Images", result.stats.unused_images),
        ("Unused Env Variables", result.stats.unused_env_variables),
        ("Duplicate Env Variables", result.stats.duplicate_env_variables),
        ("Unused SQL Files", result.stats.unused_sql_files),
        ("Unused Config Files", result.stats.unused_config_files),
        ("Potential LOC Removed", result.stats.potential_loc_removed),
    ]
    for label, value in rows:
        if value or label in {
            "Unused Python Files",
            "Unused React Components",
            "Unused Functions",
            "Unused Classes",
            "Unused Images",
            "Unused Env Variables",
            "Potential LOC Removed",
        }:
            stats_table.add_row(label, str(value))

    console.print(stats_table)
    console.print("─" * 26)
    console.print()

    risk_style = {
        "NONE": "green",
        "LOW": "green",
        "MEDIUM": "yellow",
        "HIGH": "red",
    }.get(result.risk_score, "white")
    console.print(Text("Health Score", style="bold"))
    health_style = "green" if result.health_score >= 80 else "yellow" if result.health_score >= 55 else "red"
    console.print(
        f"  [{health_style}]{result.health_score}/100 ({result.health_grade})[/{health_style}]"
        f"  [dim]{result.health_label}[/dim]"
    )
    console.print()
    console.print(Text("Risk Score", style="bold"))
    console.print(f"  [{risk_style}]{result.risk_score}[/{risk_style}]")
    console.print()
    console.print(Text("Estimated Cleanup Time", style="bold"))
    console.print(f"  {result.estimated_cleanup_minutes} minutes")
    console.print()

    if not result.findings:
        console.print("[green]No dead code detected.[/green]")
        return

    by_kind: dict[FindingKind, list] = defaultdict(list)
    for finding in result.findings:
        by_kind[finding.kind].append(finding)

    for kind, items in by_kind.items():
        label = KIND_LABELS.get(kind, kind.value)
        console.print(Text(f"{label} ({len(items)})", style="bold magenta"))
        limit = len(items) if verbose else min(len(items), 15)
        for finding in items[:limit]:
            loc = finding.location
            console.print(f"  • {finding.name}")
            console.print(f"    [dim]{loc}[/dim]")
            if verbose:
                console.print(f"    [dim]Reason: {finding.reason}[/dim]")
        if len(items) > limit:
            console.print(f"  [dim]… and {len(items) - limit} more (use --verbose)[/dim]")
        console.print()
