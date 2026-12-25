"""Drive the WPF test application with a scripted MCP client: no AI involved.

Run it with ``uv run python examples/fill_form.py <path to WpfApplication.exe>``.
"""

import asyncio
import re
import sys
from typing import Any

from mcp import Client, StdioServerParameters


async def main(app: str) -> None:
    """Fill in a text box, tick a check box and close the application."""
    server = StdioServerParameters(command="uv", args=["run", "flaui-mcp", "--allow-process", app])
    async with Client(server) as client:

        async def call(tool: str, **arguments: Any) -> str:
            result = await client.call_tool(tool, arguments)
            text = result.content[0].text
            if result.is_error:
                raise RuntimeError(f"{tool}: {text}")
            return text

        await call("launch_app", executable=app)
        try:
            tree = await call("snapshot")
            box = re.search(r"Edit #TextBox \[(\w+)\]", tree)[1]
            check = re.search(r'CheckBox "Test Checkbox" #SimpleCheckBox \[(\w+)\]', tree)[1]

            print(await call("set_value", element="Edit #TextBox", ref=box, value="hello"))
            print(await call("toggle", element='CheckBox "Test Checkbox"', ref=check))
            print(await call("wait_for", condition="checked", ref=check))
        finally:
            await call("close_app", force=True)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
