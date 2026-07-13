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
        # Preserve plugin registration order
        return [(p.name, results[p.name]) for p in plugins]

    def _run_plugin(
        self,
        plugin: Plugin,
        project: Project,
        cache: ScanCache | None,
    ) -> list[Finding]:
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
        if finding.kind.value.endswith("_file") or "component" in finding.kind.value:
            candidate = project.root / finding.path
            if candidate.is_file():
                return project.line_count(candidate)
        return 0
