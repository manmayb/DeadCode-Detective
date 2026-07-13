"""Plugin interface — every detector implements this contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deadcode.core.models import Finding
    from deadcode.core.project import Project


class Plugin(ABC):
    """Contract implemented by every detector.

    A plugin inspects a read-only :class:`~deadcode.core.project.Project` and
    returns findings. Implementations must be pure and side-effect-free (no writes,
    no network) so they are safe to run in parallel and to cache. The ``name`` must
    be unique and stable — it keys cache files and appears in ``plugins_run``.

    Extension points: add a subclass and register it in
    :func:`~deadcode.core.plugin_manager.load_builtin_plugins`
    (see docs/plugin-system.md).
    """

    name: str = "base"

    @abstractmethod
    def supported_extensions(self) -> list[str]:
        """Return the file extensions this plugin handles (e.g. ``['.py']``).

        Currently informational/documentational — the scanner does not filter by
        it; plugins query the ``Project`` for what they need inside :meth:`scan`.
        """

    @abstractmethod
    def scan(self, project: Project) -> list[Finding]:
        """Analyze ``project`` and return a list of dead-code findings.

        Args:
            project: Read-only, indexed view of the repository.

        Returns:
            Findings for this plugin (may be empty).
        """

    def report(self) -> str:
        """Return an optional human-readable plugin summary (defaults to ``name``)."""
        return self.name
