"""Scripted MCP client over stdio against the wrapper's test applications.

Set ``FLAUI_MCP_TEST_APPS`` to the wrapper's ``test_applications`` folder.
"""

import os
import re
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from anyio.from_thread import BlockingPortal, start_blocking_portal
from mcp import Client, StdioServerParameters

APPS = {
    "winforms": ("WinFormsApplication", "WinFormsApplication.exe"),
    "wpf": ("WPFApplication", "WpfApplication.exe"),
}


def app_path(app: str) -> Path:
    """Locate a test application or skip."""
    root = os.environ.get("FLAUI_MCP_TEST_APPS")
    if not root:
        pytest.skip("Set FLAUI_MCP_TEST_APPS to the wrapper's test_applications folder.")
    path = Path(root, *APPS[app])
    if not path.is_file():
        pytest.fail(f"Test application not found: {path}")
    return path


@dataclass
class Harness:
    """A connected client and the application it launched."""

    portal: BlockingPortal
    client: Client
    app: str = ""
    backend: str = ""
    pid: int = 0
    window_id: int = 0

    def call(self, tool: str, **arguments: Any) -> Any:
        """Call a tool and return the raw result."""
        return self.portal.call(self.client.call_tool, tool, arguments)

    def ok(self, tool: str, **arguments: Any) -> Any:
        """Call a tool that must succeed; return structured output, or the text."""
        result = self.call(tool, **arguments)
        assert not result.is_error, f"{tool}: {result.content[0].text}"
        if result.structured_content is None:
            return getattr(result.content[0], "text", result.content[0])
        return result.structured_content.get("result", result.structured_content)

    def refused(self, tool: str, **arguments: Any) -> str:
        """Call a tool that must fail; return the error text."""
        result = self.call(tool, **arguments)
        assert result.is_error, f"{tool} unexpectedly succeeded"
        return result.content[0].text

    def on(self, ref: str) -> dict[str, str]:
        """The arguments that name an element: its ref and its description."""
        found = self.ok("get_properties", ref=ref)
        name = " ".join(found["name"].split()).replace('"', "'")
        if name:
            text = f'{found["control_type"]} "{name}"'
        else:
            text = (
                f"{found['control_type']} #{found['automation_id']}"
                if found["automation_id"]
                else found["control_type"]
            )
        return {"ref": ref, "element": text}

    def target(self, automation_id: str) -> dict[str, str]:
        """Find an element by AutomationId and name it."""
        return self.on(self.ref(automation_id))

    def snapshot(self, **arguments: Any) -> str:
        """Snapshot the launched window."""
        return self.ok("snapshot", window_id=self.window_id, **arguments)

    def ref(self, automation_id: str) -> str:
        """Find one element by AutomationId and return its ref."""
        found = self.ok("find_element", automation_id=automation_id, window_id=self.window_id)
        assert found["total"] >= 1, f"#{automation_id} not found"
        return found["elements"][0]["ref"]

    def line(self, snapshot: str, marker: str) -> str:
        """Return the snapshot line containing a marker."""
        return next(line for line in snapshot.splitlines() if re.search(marker, line))


def connect(arguments: list[str]) -> Iterator[Harness]:
    """Run a server subprocess and connect a client to it."""
    parameters = StdioServerParameters(command="uv", args=["run", "flaui-mcp", *arguments])
    with start_blocking_portal() as portal:
        with portal.wrap_async_context_manager(Client(parameters)) as client:
            yield Harness(portal, client)


@pytest.fixture(scope="module", params=[(a, b) for a in APPS for b in ("uia3", "uia2")], ids="-".join)
def harness(request: pytest.FixtureRequest) -> Iterator[Harness]:
    """One server and one freshly launched app per application and backend."""
    app, backend = request.param
    path = app_path(app)
    for h in connect(["--allow-process", str(path), "--backend", backend]):
        info = h.ok("launch_app", executable=str(path))
        h.app, h.backend, h.pid = app, backend, info["pid"]
        h.window_id = info["windows"][0]["window_id"]
        try:
            yield h
        finally:
            if h.call("close_app", pid=h.pid, force=True).is_error:
                # Only ever the process this fixture started.
                subprocess.run(["taskkill", "/F", "/PID", str(h.pid)], check=False, capture_output=True)
