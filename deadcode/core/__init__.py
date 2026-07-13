"""Core package exports."""

from deadcode.core.models import Finding, FindingKind, ScanResult, ScanStats
from deadcode.core.plugin import Plugin
from deadcode.core.project import Project
from deadcode.core.scanner import Scanner

__all__ = [
    "Finding",
    "FindingKind",
    "Plugin",
    "Project",
    "ScanResult",
    "ScanStats",
    "Scanner",
]

