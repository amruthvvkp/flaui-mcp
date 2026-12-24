"""Measure flaui-mcp and Playwright MCP the same way, for docs/playwright-mcp-comparison.md.

Needs Node.js and Microsoft Edge. Downloads the pinned @playwright/mcp with npx. No desktop input.
Usage: ``uv run python scripts/compare_playwright.py <scratch folder>``.
"""

import asyncio
import json
import sys
from typing import Any
from urllib.parse import quote

from mcp import Client, StdioServerParameters

PLAYWRIGHT = "@playwright/mcp@0.0.88"
# A web page with the controls of the wrapper test apps' Simple Controls tab.
FORM = (
    "<title>Form</title><h1>Simple Controls</h1><label>Text <input value='Test TextBox'></label>"
    "<input type=password aria-label=Password><select aria-label=Combo><option>Item 1<option>Item 2"
    "<option>Item 3<option>Item 4</select><select size=2 aria-label=List><option>ListBox Item #1"
    "<option>ListBox Item #2</select><label><input type=checkbox>Test Checkbox</label>"
    "<label><input type=checkbox>3-Way Test Checkbox</label><label><input type=radio name=r>RadioButton1</label>"
    "<label><input type=radio name=r>RadioButton2</label><progress value=50 max=100></progress>"
    "<input type=range min=0 max=10 value=5 aria-label=Slider><button>Invoke me!</button><button>ContextMenu</button>"
)


def size(value: Any) -> int:
    """Characters of compact JSON."""
    return len(json.dumps(value, separators=(",", ":")))


def describe(label: str, tools: list[dict]) -> None:
    """Print tool list measurements."""
    parameters = [p for t in tools for p in t["inputSchema"].get("properties", {}).values()]
    without = [{k: v for k, v in t.items() if k != "outputSchema"} for t in tools]
    print(
        f"{label}: {len(tools)} tools, {size(tools)} chars, {size(without)} without output schemas, "
        f"{sum('outputSchema' in t for t in tools)} with output schema, "
        f"{sum('description' in p for p in parameters)}/{len(parameters)} parameters described, "
        f"{sum(t['inputSchema'].get('additionalProperties') is False for t in tools)} reject unknown arguments"
    )


async def tool_list(client: Client) -> list[dict]:
    """Tools as sent over the wire."""
    return [t.model_dump(by_alias=True, exclude_none=True) for t in (await client.list_tools()).tools]


async def main() -> None:
    """Measure both servers."""
    scratch = sys.argv[1]
    async with Client(StdioServerParameters(command="uv", args=["run", "flaui-mcp"])) as client:
        describe("flaui-mcp", await tool_list(client))
        unknown = await client.call_tool("list_windows", {"nonsense": 1})
        print(f"flaui-mcp unknown argument: is_error={unknown.is_error}")
    arguments = ["/c", "npx", "-y", PLAYWRIGHT, "--headless", "--isolated", "--browser", "msedge"]
    arguments += ["--output-dir", scratch]
    async with Client(StdioServerParameters(command="cmd", args=arguments, cwd=scratch)) as client:
        describe("playwright-mcp", await tool_list(client))
        await client.call_tool("browser_navigate", {"url": "data:text/html," + quote(FORM)})
        result = await client.call_tool("browser_snapshot", {})
        text = getattr(result.content[0], "text", "")
        tree = text.split("```yaml\n")[1].split("```")[0].strip()
        print(f"playwright-mcp form snapshot: {len(tree.splitlines())} lines, {len(tree)} chars (tree only)")
        stale = await client.call_tool("browser_click", {"target": "e999"})
        print("playwright-mcp stale ref:", getattr(stale.content[0], "text", ""))


asyncio.run(main())
