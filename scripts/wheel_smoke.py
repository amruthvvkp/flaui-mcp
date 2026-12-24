"""Smoke-test an installed flaui-mcp wheel. Run with ``python -I`` from outside the checkout.

Starts the installed console script over stdio and lists its tools. No desktop is needed.
"""

import asyncio
import shutil
import sys
import sysconfig
from pathlib import Path

from mcp import Client, StdioServerParameters

import flaui_mcp

EXPECTED_TOOLS = 18


async def main() -> None:
    """Check the import location, the console script and the tool list."""
    purelib = Path(sysconfig.get_paths()["purelib"]).resolve()
    assert Path(flaui_mcp.__file__).resolve().is_relative_to(purelib), f"not installed: {flaui_mcp.__file__}"
    script = shutil.which("flaui-mcp", path=sysconfig.get_paths()["scripts"])
    assert script, "the flaui-mcp console script is missing"
    async with Client(StdioServerParameters(command=script, args=[])) as client:
        tools = (await client.list_tools()).tools
        refused = await client.call_tool("launch_app", {"executable": "notepad.exe"})
    assert len(tools) == EXPECTED_TOOLS, f"expected {EXPECTED_TOOLS} tools, got {len(tools)}"
    # A refusal from the allow-list also proves that .NET and the wrapper DLLs loaded.
    assert refused.is_error and "allow-list" in refused.content[0].text, refused.content[0]
    print(f"wheel smoke passed on Python {sys.version.split()[0]}")


asyncio.run(main())
