"""Plugin interface — every detector implements this contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deadcode.core.models import Finding
    from deadcode.core.project import Project


class Plugin(ABC):
    """Base class for language / domain detectors."""

    name: str = "base"

    @abstractmethod
    def supported_extensions(self) -> list[str]:
        """File extensions this plugin cares about (e.g. ``['.py']``)."""

    @abstractmethod
    def scan(self, project: Project) -> list[Finding]:
        """Analyze the project and return dead-code findings."""

    def report(self) -> str:
        """Optional human-readable plugin summary."""
        return self.name
