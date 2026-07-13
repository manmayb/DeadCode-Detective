"""CLI entry point: ``deadcode scan``."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from deadcode import __version__
from deadcode.core.config import load_full_config
from deadcode.core.fixer import apply_safe_fixes
from deadcode.core.scanner import Scanner
from deadcode.reporters import write_report
from deadcode.reporters.github import render_github
from deadcode.reporters.terminal import print_terminal

app = typer.Typer(
    name="deadcode",
    help="DeadCode Detective — find code that nobody uses.",
    add_completion=False,
    no_args_is_help=True,
)


def _version_callback(value: bool) -> None:
    """Eager ``--version`` handler: print the version and exit.

    Wired via Typer's ``callback=`` (an indirect reference the Python parser now
    counts, so this function is not flagged as unused).
    """
    if value:
        typer.echo(f"deadcode-detective {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None,
        "--version",
        "-V",
        callback=_version_callback,
        is_eager=True,
        help="Show version and exit.",
    ),
) -> None:
    """DeadCode Detective CLI."""


@app.command()
def scan(
    path: Path = typer.Argument(
        Path("."),
        exists=True,
        file_okay=False,
        dir_okay=True,
        readable=True,
        help="Repository or subdirectory to scan.",
    ),
    json_out: bool = typer.Option(False, "--json", help="Emit JSON report to stdout."),
    markdown: bool = typer.Option(False, "--markdown", help="Emit Markdown report to stdout."),
    html: bool = typer.Option(False, "--html", help="Emit HTML report to stdout."),
    github: bool = typer.Option(
        False,
        "--github",
        help="Emit GitHub Actions Markdown with workflow annotations.",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Write report to a file.",
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show all findings and reasons."),
    ignore: Optional[list[str]] = typer.Option(
        None,
        "--ignore",
        "-i",
        help="Ignore pattern (repeatable). Merges with .deadcodeignore / pyproject.toml.",
    ),
    jobs: Optional[int] = typer.Option(
        None,
        "--jobs",
        "-j",
        help="Parallel plugin workers (default: auto).",
    ),
    no_cache: bool = typer.Option(
        False,
        "--no-cache",
        help="Disable incremental cache.",
    ),
    clear_cache: bool = typer.Option(
        False,
        "--clear-cache",
        help="Clear the incremental cache and exit.",
    ),
    no_fail: bool = typer.Option(
        False,
        "--no-fail",
        help="Always exit 0 even when findings exist.",
    ),
    fix: bool = typer.Option(
        False,
        "--fix",
        help="Delete unused files safely (whole files only). Use with --dry-run first.",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="With --fix, show what would be deleted without writing.",
    ),
) -> None:
    """Scan a project for unused code and assets."""
    root = path.resolve()
    config = load_full_config(root).merge_cli(
        ignore=list(ignore or []),
        jobs=jobs,
        no_cache=no_cache,
        no_fail=no_fail,
    )

    if clear_cache:
        from deadcode.core.cache import ScanCache

        ScanCache(root, config.cache_dir).clear()
        typer.echo(f"Cleared cache at {root / config.cache_dir}")
        raise typer.Exit(0)

    if fix and not dry_run and not no_cache:
        # Avoid stale cache after deletions
        no_cache = True
        config = config.merge_cli(no_cache=True)

    scanner = Scanner(
        root,
        ignore=config.ignore,
        config=config,
        jobs=config.jobs or None,
        use_cache=config.cache,
    )
    result = scanner.scan()

    fmt = "terminal"
    if json_out:
        fmt = "json"
    elif markdown:
        fmt = "markdown"
    elif html:
        fmt = "html"
    elif github:
        fmt = "github"

    if fmt == "terminal":
        print_terminal(result, verbose=verbose)
        if output:
            text = write_report(result, "terminal")
            output.write_text(text, encoding="utf-8")
    elif fmt == "github":
        text = render_github(result)
        if output:
            output.write_text(text, encoding="utf-8")
        else:
            typer.echo(text)
    else:
        text = write_report(result, fmt, str(output) if output else None)
        if not output:
            typer.echo(text, nl=False if text.endswith("\n") else True)

    if fix or dry_run:
        # --dry-run alone implies preview of safe fixes
        report = apply_safe_fixes(result, dry_run=dry_run or not fix)
        _print_fix_report(report, dry_run=dry_run or not fix)

    if config.fail_on_findings and result.findings:
        raise typer.Exit(code=1)
    raise typer.Exit(code=0)


def _print_fix_report(report, *, dry_run: bool) -> None:
    console = Console()
    console.print()
    title = "Safe fix (dry-run)" if dry_run else "Safe fix"
    console.print(f"[bold]{title}[/bold]")
    if not report.actions:
        console.print("  [dim]No deletable unused files.[/dim]")
    for action in report.actions:
        mark = "would delete" if action.dry_run else ("deleted" if action.deleted else "skipped")
        console.print(f"  • [{mark}] {action.path} — {action.message}")
    symbol_skips = len(report.skipped)
    if symbol_skips:
        console.print(
            f"  [dim]{symbol_skips} symbol-level finding(s) left untouched "
            "(functions/classes/routes/env — not safe for auto-delete).[/dim]"
        )


if __name__ == "__main__":
    app()
