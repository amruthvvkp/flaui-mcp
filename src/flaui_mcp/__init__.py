"""MCP server for driving Windows desktop applications through FlaUI."""

from importlib.metadata import version

#: The installed version. Releases take it from the git tag, so it is not written here.
__version__ = version("flaui-mcp")
