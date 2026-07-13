"""Report formatters."""

from __future__ import annotations

from deadcode.core.models import ScanResult
from deadcode.reporters.html import render_html
from deadcode.reporters.json_reporter import render_json
from deadcode.reporters.markdown import render_markdown
from deadcode.reporters.terminal import render_terminal

__all__ = [
    "render_html",
    "render_json",
    "render_markdown",
    "render_terminal",
    "write_report",
]


def write_report(result: ScanResult, fmt: str, path: str | None = None) -> str:
    """Render a report and optionally write it to disk. Returns the text."""
    if fmt == "json":
        text = render_json(result)
    elif fmt == "markdown":
        text = render_markdown(result)
    elif fmt == "html":
        text = render_html(result)
    elif fmt == "github":
        from deadcode.reporters.github import render_github

        text = render_github(result)
    else:
        text = render_terminal(result)

    if path:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    return text
