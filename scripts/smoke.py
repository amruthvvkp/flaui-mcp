"""Drive one test app through the server over stdio and print tool output (no mouse or keyboard)."""

import asyncio
import os
import sys
import time

from mcp import Client, StdioServerParameters


async def main() -> None:
    """Launch, snapshot, screenshot size, close."""
    exe = sys.argv[1]
    args = ["run", "flaui-mcp", "--allow-process", os.path.abspath(exe), *sys.argv[2:]]
    async with Client(StdioServerParameters(command="uv", args=args)) as client:
        for name, params in [
            ("launch_app", {"executable": os.path.abspath(exe)}),
            ("snapshot", {}),
            ("snapshot", {}),
            ("screenshot", {}),
            ("close_app", {}),
        ]:
            started = time.perf_counter()
            result = await client.call_tool(name, params)
            elapsed = time.perf_counter() - started
            block = result.content[0]
            text = getattr(block, "text", None) or f"<{block.type} {len(block.data)} base64 chars>"
            print(f"== {name} error={result.is_error} {elapsed:.2f}s {len(text)} chars\n{text[:6000]}")


asyncio.run(main())
