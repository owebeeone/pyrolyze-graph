"""Toolkit-independent graph model and interactive layout."""

from .scene import Graph, Node, Palette, Scene

__all__ = ["Graph", "Node", "Palette", "Scene", "graph_view"]


def graph_view(backend: str):
    """Load one native PyRolyze component without importing the other toolkits."""
    from importlib import import_module

    import pyrolyze  # noqa: F401 - install the component import hook

    if backend not in ("qt6", "tk", "appkit"):
        raise ValueError("Unknown graph backend")
    return import_module(f".{backend}_view", __name__).GraphView
