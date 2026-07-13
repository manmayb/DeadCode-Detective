"""Plugin registry and loader."""

from __future__ import annotations

from deadcode.core.plugin import Plugin


def load_builtin_plugins() -> list[Plugin]:
    """Instantiate the built-in detectors in their canonical order.

    The order (python → react → assets → env) is deliberate: it fixes report
    grouping and reflects a confidence gradient from AST-based detection to
    whole-repo text heuristics (see docs/adr/0003-plugin-architecture.md).
    Imports are deferred to keep import-time cost low and avoid cycles.

    Returns:
        Freshly constructed plugin instances in registration order.
    """
    from deadcode.plugins.assets.plugin import AssetsPlugin
    from deadcode.plugins.env.plugin import EnvPlugin
    from deadcode.plugins.python.plugin import PythonPlugin
    from deadcode.plugins.react.plugin import ReactPlugin

    return [
        PythonPlugin(),
        ReactPlugin(),
        AssetsPlugin(),
        EnvPlugin(),
    ]


class PluginManager:
    """Holds the ordered set of plugins a scan will run.

    Defaults to the builtins but accepts an explicit list for tests or custom
    embeddings. There is no third-party discovery yet (see docs/roadmap.md).
    """

    def __init__(self, plugins: list[Plugin] | None = None) -> None:
        """Store the provided plugins, or load the builtins when ``None``."""
        self.plugins = plugins if plugins is not None else load_builtin_plugins()

    def all(self) -> list[Plugin]:
        """Return a shallow copy of the registered plugins, in order."""
        return list(self.plugins)

    def by_name(self, name: str) -> Plugin | None:
        """Return the plugin whose ``name`` matches, or ``None`` if absent."""
        for plugin in self.plugins:
            if plugin.name == name:
                return plugin
        return None
