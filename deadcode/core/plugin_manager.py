"""Plugin registry and loader."""

from __future__ import annotations

from deadcode.core.plugin import Plugin


def load_builtin_plugins() -> list[Plugin]:
    """Instantiate all built-in detectors."""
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
    def __init__(self, plugins: list[Plugin] | None = None) -> None:
        self.plugins = plugins if plugins is not None else load_builtin_plugins()

    def all(self) -> list[Plugin]:
        return list(self.plugins)

    def by_name(self, name: str) -> Plugin | None:
        for plugin in self.plugins:
            if plugin.name == name:
                return plugin
        return None
