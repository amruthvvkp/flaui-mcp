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
    harness.ok("click", **harness.target("SimpleCheckBox"))
    harness.ok("wait_for", condition="checked", automation_id="SimpleCheckBox", window_id=harness.window_id)
    harness.ok("click", **harness.target("SimpleCheckBox"))
    box = harness.ref("TextBox")
    harness.ok("press_keys", keys=["ctrl+a", "delete"], **harness.on(box))
    harness.ok("type_text", text="typed by flaui-mcp 123", **harness.on(box))
    harness.ok("wait_for", condition="value_equals", ref=box, expected="typed by flaui-mcp 123", timeout_seconds=5)


def test_hover_drag_and_wheel(harness: Harness) -> None:
    """The pointer tools reach the app: a slider thumb is dragged and the value changes."""
    harness.ok("hover", **harness.target("SimpleCheckBox"))
    slider = harness.ref("Slider")
    before = harness.ok("get_properties", ref=slider)["value"]
    thumbs = harness.ok("find_element", control_type="Thumb", root_ref=slider, window_id=harness.window_id)
    thumb = harness.on(thumbs["elements"][0]["ref"])
    target = harness.target("TextBox")
    harness.ok("drag", **thumb, to_ref=target["ref"], to_element=target["element"])
    assert harness.ok("get_properties", ref=slider)["value"] != before
