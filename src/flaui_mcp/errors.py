"""Errors whose message is returned to the agent."""

from mcp.server.mcpserver.exceptions import ToolError


class FlaUIMCPError(ToolError):
    """Base error: the message tells the agent what to do next."""


class NotAllowedError(FlaUIMCPError):
    """The action was refused by a safety rule."""


class StaleRefError(FlaUIMCPError):
    """The ref is unknown, old, or its element is gone."""


class UnsupportedActionError(FlaUIMCPError):
    """The element does not support the requested action."""
