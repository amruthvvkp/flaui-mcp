"""Real mouse and keyboard input. These take over the desktop, so they run only on request."""

import os

import pytest
from conftest import Harness

pytestmark = [
    pytest.mark.real_input,
    pytest.mark.skipif(
        os.environ.get("FLAUI_MCP_REAL_INPUT") != "1", reason="Set FLAUI_MCP_REAL_INPUT=1; takes over the desktop."
    ),
]


def test_click_and_type(harness: Harness) -> None:
    """One click and a little typing reach the app under test."""
    harness.ok("click", ref=harness.ref("SimpleCheckBox"))
    harness.ok("wait_for", condition="checked", automation_id="SimpleCheckBox", window_id=harness.window_id)
    harness.ok("click", ref=harness.ref("SimpleCheckBox"))
    box = harness.ref("TextBox")
    harness.ok("press_keys", keys=["ctrl+a", "delete"], ref=box)
    harness.ok("type_text", text="typed by flaui-mcp 123", ref=box)
    harness.ok("wait_for", condition="value_equals", ref=box, expected="typed by flaui-mcp 123", timeout_seconds=5)
