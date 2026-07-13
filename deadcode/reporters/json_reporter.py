"""JSON report."""

from __future__ import annotations

import json
from dataclasses import asdict

from deadcode.core.models import ScanResult


def render_json(result: ScanResult) -> str:
    """Render a scan result as pretty-printed JSON.

    This is the stable machine-readable contract consumed by the VS Code extension
    and any scripting integration (schema documented in docs/reporters.md#json).

    Args:
        result: The finalized scan result.

    Returns:
        A JSON string (indent 2, trailing newline).
    """
    payload = {
        "repository": str(result.root),
        "risk_score": result.risk_score,
        "health": {
            "score": result.health_score,
            "grade": result.health_grade,
            "label": result.health_label,
            "summary": result.health_summary,
        },
        "estimated_cleanup_minutes": result.estimated_cleanup_minutes,
        "plugins_run": result.plugins_run,
        "stats": asdict(result.stats),
        "findings": [
            {
                "kind": f.kind.value,
                "name": f.name,
                "path": f.path,
                "line": f.line,
                "reason": f.reason,
                "plugin": f.plugin,
                "meta": f.meta,
            }
            for f in result.findings
        ],
    }
    return json.dumps(payload, indent=2) + "\n"
