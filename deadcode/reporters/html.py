"""Simple self-contained HTML report."""

from __future__ import annotations

import html
from collections import defaultdict

from deadcode.core.models import FindingKind, ScanResult
from deadcode.reporters.terminal import KIND_LABELS


def render_html(result: ScanResult) -> str:
    """Render a scan result as a single self-contained HTML page.

    All CSS is inlined and no external assets are referenced, so the output is safe
    to publish as a CI artifact. All dynamic text is HTML-escaped.

    Args:
        result: The finalized scan result.

    Returns:
        A complete HTML document string.
    """
    rows = []
    by_kind: dict[FindingKind, list] = defaultdict(list)
    for finding in result.findings:
        by_kind[finding.kind].append(finding)

    sections = []
    for kind, items in by_kind.items():
        label = html.escape(KIND_LABELS.get(kind, kind.value))
        lis = "\n".join(
            f"<li><strong>{html.escape(f.name)}</strong> "
            f"<code>{html.escape(f.location)}</code>"
            f"<div class='reason'>{html.escape(f.reason)}</div></li>"
            for f in items
        )
        sections.append(f"<h2>{label} ({len(items)})</h2><ul>{lis}</ul>")

    stats = result.stats
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>DeadCode Detective Report</title>
  <style>
    :root {{
      --bg: #0f1419;
      --fg: #e7ecf1;
      --muted: #8b9aab;
      --accent: #3db8a0;
      --card: #1a222c;
    }}
    body {{
      font-family: "IBM Plex Sans", "Segoe UI", sans-serif;
      background: radial-gradient(ellipse at top, #1a2a32, var(--bg));
      color: var(--fg);
      margin: 0;
      padding: 2.5rem;
      line-height: 1.5;
    }}
    h1 {{ color: var(--accent); letter-spacing: -0.02em; }}
    h2 {{ margin-top: 2rem; font-size: 1.1rem; }}
    .meta {{ color: var(--muted); }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      gap: 0.75rem;
      margin: 1.5rem 0;
    }}
    .stat {{
      background: var(--card);
      padding: 1rem;
      border-radius: 8px;
    }}
    .stat .n {{ font-size: 1.6rem; font-weight: 700; color: var(--accent); }}
    .stat .l {{ color: var(--muted); font-size: 0.85rem; }}
    code {{ color: #9ecbff; }}
    .reason {{ color: var(--muted); font-size: 0.9rem; }}
    ul {{ padding-left: 1.2rem; }}
    li {{ margin: 0.5rem 0; }}
  </style>
</head>
<body>
  <h1>DeadCode Detective</h1>
  <p class="meta">Repository: <code>{html.escape(str(result.root))}</code></p>
  <p class="meta">Health: <strong>{result.health_score}/100 ({html.escape(result.health_grade)})</strong>
     · Risk: <strong>{html.escape(result.risk_score)}</strong>
     · Cleanup estimate: {result.estimated_cleanup_minutes} minutes</p>
  <div class="stats">
    <div class="stat"><div class="n">{stats.unused_python_files}</div><div class="l">Python files</div></div>
    <div class="stat"><div class="n">{stats.unused_react_components}</div><div class="l">React components</div></div>
    <div class="stat"><div class="n">{stats.unused_functions}</div><div class="l">Functions</div></div>
    <div class="stat"><div class="n">{stats.unused_classes}</div><div class="l">Classes</div></div>
    <div class="stat"><div class="n">{stats.unused_fastapi_routes}</div><div class="l">FastAPI routes</div></div>
    <div class="stat"><div class="n">{stats.unused_images}</div><div class="l">Images</div></div>
    <div class="stat"><div class="n">{stats.unused_env_variables}</div><div class="l">Env vars</div></div>
    <div class="stat"><div class="n">{stats.unused_sql_files}</div><div class="l">SQL files</div></div>
    <div class="stat"><div class="n">{stats.potential_loc_removed}</div><div class="l">Potential LOC</div></div>
  </div>
  {''.join(sections) if sections else '<p>No dead code detected.</p>'}
</body>
</html>
"""
