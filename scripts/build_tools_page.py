"""Generate ``docs/control/tools.md`` from the live tool definitions. Run before ``zensical build``.

The page is what a client receives from ``tools/list``, so it cannot drift from the server. No desktop, .NET or
Windows is needed: the tools are listed, never called.
"""

import asyncio
from pathlib import Path
from typing import Any

from mcp import Client
from mcp.types import Tool

from flaui_mcp.server import Worker, build_server

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "control" / "tools.md"

INTRO = """\
# Tools

Every tool of Standard Core (`--profile control`), generated from the server. "Real input" tools move the pointer or type, so the
application must be in front. The others work through UI Automation patterns.

Action tools take `ref`, from `snapshot` or `find_element`, and `element`, the element's type and name as the snapshot
shows them. See [How it works](how-it-works.md).
"""


def _no_session() -> Any:
    raise RuntimeError("The tools are only listed here.")


async def list_tools() -> list[Tool]:
    """Return the tools as a client sees them."""
    async with Client(build_server(Worker(_no_session))) as client:
        return (await client.list_tools()).tools


def kind(tool: Tool) -> str:
    """Describe what a tool may do, from its annotations and description."""
    notes = tool.annotations
    if notes and notes.read_only_hint:
        return "Reads"
    if notes and notes.destructive_hint:
        return "Closes the application"
    description = tool.description or ""
    if "the real mouse" in description or "the real keyboard" in description:
        return "Real input"
    return "Real input only without a pattern" if "mouse wheel" in description else "Acts"


def type_name(schema: dict[str, Any]) -> str:
    """Write a JSON schema type the way a person would."""
    if "anyOf" in schema:
        return " or ".join(type_name(s) for s in schema["anyOf"] if s.get("type") != "null")
    if "enum" in schema:
        return ", ".join(f"`{value}`" for value in schema["enum"])
    if schema.get("type") == "array":
        return f"list of {type_name(schema['items'])}"
    name = {"string": "text", "integer": "whole number", "boolean": "true/false"}.get(schema["type"], schema["type"])
    if "minimum" in schema and "maximum" in schema:
        name += f", {schema['minimum']:g} to {schema['maximum']:g}"
    return name


def default(name: str, schema: dict[str, Any], required: list[str]) -> str:
    """Return the default value for the table."""
    if name in required:
        return "**required**"
    value = schema.get("default")
    return "" if value in ("", None) else f"`{str(value).lower() if isinstance(value, bool) else value}`"


def render(tools: list[Tool]) -> str:
    """Return the page."""
    lines = [INTRO, "| Tool | What it does | Kind |", "|---|---|---|"]
    lines += [f"| [`{t.name}`](#{t.name}) | {t.description} | {kind(t)} |" for t in tools]
    for tool in tools:
        lines += ["", f"## `{tool.name}` {{ #{tool.name} }}", "", f"{tool.description}", ""]
        properties = tool.input_schema["properties"]
        if not properties:
            lines.append("No arguments.")
            continue
        lines += ["| Argument | Type | Default | Description |", "|---|---|---|---|"]
        required = tool.input_schema.get("required", [])
        for name, schema in properties.items():
            lines.append(
                f"| `{name}` | {type_name(schema)} | {default(name, schema, required)} | {schema['description']} |"
            )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(render(asyncio.run(list_tools())), encoding="utf-8", newline="\n")
    print(f"Written: {OUTPUT.name}")
