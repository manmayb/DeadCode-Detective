"""Shared data models for scan results and the project graph."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class FindingKind(str, Enum):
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
    kind: FindingKind
    name: str
    path: str
    reason: str
    line: int | None = None
    plugin: str = ""
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def location(self) -> str:
        if self.line is not None:
            return f"{self.path}:{self.line}"
        return self.path


@dataclass
class ScanStats:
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
        self.findings.append(finding)
        self.stats.bump(finding.kind, loc)

    def finalize(self, *, file_count: int | None = None) -> None:
        total = len(self.findings)
        loc = self.stats.potential_loc_removed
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
