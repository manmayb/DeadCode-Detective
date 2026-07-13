"""Orchestrates discovery, plugins, caching, and parallel scanning."""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from deadcode.core.cache import ScanCache
from deadcode.core.config import Config, load_full_config
from deadcode.core.models import Finding, ScanResult
from deadcode.core.plugin import Plugin
from deadcode.core.plugin_manager import PluginManager
from deadcode.core.project import Project


class Scanner:
    """Coordinates a full repository scan.

    The Scanner executes every registered plugin (serially or in parallel),
    aggregates their findings, estimates removable lines of code, and finalizes a
    :class:`~deadcode.core.models.ScanResult` with risk and health metrics. It is
    the single entry point used by the CLI and by tests.

    Collaborators:
        - :class:`~deadcode.core.project.Project` for file discovery/indexing.
        - :class:`~deadcode.core.plugin_manager.PluginManager` for the detectors.
        - :class:`~deadcode.core.cache.ScanCache` for incremental reuse.
        - :class:`~deadcode.core.config.Config` for merged settings.

    Thread safety:
        One ``Scanner`` drives one ``scan()`` call. Plugins run against a
        read-only ``Project`` and must not share mutable state; results are
        re-ordered to plugin registration order for determinism.
    """

    def __init__(
        self,
        root: Path,
        *,
        ignore: list[str] | None = None,
        plugins: PluginManager | None = None,
        config: Config | None = None,
        jobs: int | None = None,
        use_cache: bool | None = None,
    ) -> None:
        """Build a scanner and resolve its effective configuration.

        Args:
            root: Repository (or subdirectory) to scan.
            ignore: Extra ignore patterns, merged on top of file-based config.
            plugins: Custom plugin registry; defaults to the builtins.
            config: Base config; defaults to ``load_full_config(root)``.
            jobs: Worker count; ``None``/``0`` means auto.
            use_cache: Force cache on/off; ``None`` keeps the config value.
        """
        self.root = root.resolve()
        base = config or load_full_config(self.root)
        self.config = base.merge_cli(
            ignore=ignore,
            jobs=jobs,
            cache=use_cache,
            no_cache=use_cache is False,
        )
        self.plugin_manager = plugins or PluginManager()

    def scan(self) -> ScanResult:
        """Run all plugins and return a finalized :class:`ScanResult`.

        Returns:
            A ``ScanResult`` with findings, aggregate stats, risk band, cleanup
            estimate, and health score already computed.
        """
        project = Project.discover(self.root, ignore=self.config.ignore)
        result = ScanResult(root=project.root)
        cache = (
            ScanCache(self.root, self.config.cache_dir) if self.config.cache else None
        )

        plugins = self.plugin_manager.all()
        jobs = self._resolve_jobs(len(plugins))

        if jobs <= 1 or len(plugins) <= 1:
            ordered = [
                (plugin.name, self._run_plugin(plugin, project, cache))
                for plugin in plugins
            ]
        else:
            ordered = self._run_parallel(plugins, project, cache, jobs)

        for name, findings in ordered:
            result.plugins_run.append(name)
            for finding in findings:
                loc = self._loc_for(project, finding)
                result.add(finding, loc=loc)

        result.finalize(file_count=len(project.files))
        return result

    def _resolve_jobs(self, plugin_count: int) -> int:
        """Decide how many worker threads to use.

        An explicit positive ``jobs`` is honored verbatim. Otherwise the count
        auto-resolves to ``min(plugin_count, cpu, 4)``: there are only a handful
        of plugins and parsing is CPU-bound under the GIL, so more threads would
        not help (see docs/performance.md).
        """
        if self.config.jobs and self.config.jobs > 0:
            return self.config.jobs
        cpu = os.cpu_count() or 2
        return max(1, min(plugin_count, cpu, 4))

    def _run_parallel(
        self,
        plugins: list[Plugin],
        project: Project,
        cache: ScanCache | None,
        jobs: int,
    ) -> list[tuple[str, list[Finding]]]:
        results: dict[str, list[Finding]] = {}
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = {
                pool.submit(self._run_plugin, plugin, project, cache): plugin.name
                for plugin in plugins
            }
            for future in as_completed(futures):
                name = futures[future]
                results[name] = future.result()
        # Futures complete in arbitrary order; re-impose registration order so
        # report output is deterministic regardless of thread scheduling.
        return [(p.name, results[p.name]) for p in plugins]

    def _run_plugin(
        self,
        plugin: Plugin,
        project: Project,
        cache: ScanCache | None,
    ) -> list[Finding]:
        """Return a plugin's findings, using the cache when available.

        On a cache hit the plugin is skipped entirely; on a miss it runs and its
        result is written back keyed by the project fingerprint.
        """
        if cache is not None:
            cached = cache.get_plugin(plugin.name, project.files)
            if cached is not None:
                return cached
        findings = plugin.scan(project)
        if cache is not None:
            cache.set_plugin(plugin.name, project.files, findings)
        return findings

    @staticmethod
    def _loc_for(project: Project, finding: Finding) -> int:
        """Estimate removable lines for a finding.

        Only whole-file findings contribute LOC (kinds ending in ``_file`` or
        naming a component); symbol-level findings return 0 because deleting them
        does not remove a whole file.
        """
        if finding.kind.value.endswith("_file") or "component" in finding.kind.value:
            candidate = project.root / finding.path
            if candidate.is_file():
                return project.line_count(candidate)
        return 0
