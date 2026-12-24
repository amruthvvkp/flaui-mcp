"""Measure snapshot size and time through the server. Usage: measure_snapshot.py <test_applications folder>."""

import asyncio
import statistics
import sys
import time
from pathlib import Path

from mcp import Client, StdioServerParameters

APPS = {"WinForms": "WinFormsApplication/WinFormsApplication.exe", "WPF": "WPFApplication/WpfApplication.exe"}
VARIANTS = {"default": {}, "interactive_only": {"interactive_only": True}, "offscreen": {"include_offscreen": True}}


async def measure(app: str, path: Path, backend: str, runs: int = 10) -> None:
    """Print one table row per variant. Tokens are estimated as characters / 4."""
    parameters = StdioServerParameters(
        command="uv", args=["run", "flaui-mcp", "--allow-process", str(path), "--backend", backend]
    )
    started = time.perf_counter()
    async with Client(parameters) as client:
        launched = await client.call_tool("launch_app", {"executable": str(path)})
        cold = time.perf_counter() - started
        assert launched.structured_content
        pid = launched.structured_content["pid"]
        try:
            await asyncio.sleep(1)
            for variant, arguments in VARIANTS.items():
                times = []
                for _ in range(runs):
                    begin = time.perf_counter()
                    result = await client.call_tool("snapshot", arguments)
                    times.append((time.perf_counter() - begin) * 1000)
                text = getattr(result.content[0], "text", "")
                elements = text.splitlines()[0].rsplit("| ", 1)[-1].split()[0]
                print(
                    f"| {app} | {backend} | {variant} | {elements} | {len(text)} | {len(text) // 4} "
                    f"| {statistics.median(times):.0f} | {max(times):.0f} |"
                )
            print(f"server start to app launched: {cold:.1f} s", file=sys.stderr)
        finally:
            await client.call_tool("close_app", {"pid": pid, "force": True})


async def main() -> None:
    """Run all app and backend combinations."""
    root = Path(sys.argv[1]).resolve()
    print("| App | Backend | Variant | Elements | Characters | ~Tokens | Median ms | Max ms |")
    print("|---|---|---|---|---|---|---|---|")
    for app, relative in APPS.items():
        for backend in ("uia3", "uia2"):
            await measure(app, root / relative, backend)


asyncio.run(main())
