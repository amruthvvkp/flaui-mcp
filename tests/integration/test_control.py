"""Control-profile tools on both applications and backends, without real mouse or keyboard input."""

import base64
import ctypes
import io
import os
import time

import pytest
from conftest import Harness, app_path, connect
from PIL import Image


def test_snapshot(harness: Harness) -> None:
    """The tree names known controls and their state, within the default caps."""
    text = harness.snapshot()
    for automation_id in ("TextBox", "SimpleCheckBox", "ListBox", "Slider"):
        assert f"#{automation_id} [" in text
    assert "(unchecked)" in harness.line(text, "#SimpleCheckBox")
    assert "CUT" not in text and len(text) < 16000
    assert harness.snapshot(max_elements=5).count("\n") == 7 - 1
    assert "CUT" in harness.snapshot(max_elements=5)


def test_list_windows_only_shows_the_app(harness: Harness) -> None:
    """Other processes on the desktop are invisible."""
    windows = harness.ok("list_windows")
    assert harness.window_id in [w["window_id"] for w in windows]
    assert {w["process"] for w in windows} == {app_path(harness.app).name}


def test_toggle_and_wait(harness: Harness) -> None:
    """Toggle changes the state and wait_for sees it."""
    ref = harness.ref("SimpleCheckBox")
    assert "now checked" in harness.ok("toggle", ref=ref)["message"]
    harness.ok("wait_for", condition="checked", ref=ref, timeout_seconds=5)
    harness.ok("toggle", ref=ref)
    harness.ok("wait_for", condition="unchecked", automation_id="SimpleCheckBox", window_id=harness.window_id)


def test_set_value(harness: Harness) -> None:
    """Text and numeric values are set through patterns."""
    box = harness.ref("TextBox")
    harness.ok("set_value", ref=box, value="from mcp")
    assert harness.ok("get_properties", ref=box)["value"] == "from mcp"
    harness.ok("wait_for", condition="value_equals", ref=box, expected="from mcp", timeout_seconds=5)
    slider = harness.ref("Slider")
    # WinForms over UIA3 has only the MSAA Value pattern, which works in percent (see WRAPPER_GAPS.md).
    percent = (harness.app, harness.backend) == ("winforms", "uia3")
    value = "70" if percent else "7"
    harness.ok("set_value", ref=slider, value=value)
    assert float(harness.ok("get_properties", ref=slider)["value"]) == float(value)


def test_select(harness: Harness) -> None:
    """Radio buttons, list items and tabs can be selected."""
    radio = harness.ref("RadioButton2")
    harness.ok("select", ref=radio)
    assert "selected" in harness.ok("get_properties", ref=radio)["states"]
    harness.ok("select", ref=harness.ref("ListBox"), item="ListBox Item #2")
    assert "(selected)" in harness.line(harness.snapshot(), '"ListBox Item #2"')
    tab = harness.line(harness.snapshot(), r"- Tab\b").split("[")[1].split("]")[0]
    harness.ok("select", ref=tab, item="Complex Controls")
    text = harness.snapshot()
    assert "(selected)" in harness.line(text, 'TabItem "Complex Controls"')
    tab = harness.line(text, r"- Tab\b").split("[")[1].split("]")[0]
    harness.ok("select", ref=tab, item="Simple Controls")


def test_select_combo_item(harness: Harness) -> None:
    """A combo box item is selected by name."""
    combo = harness.ref("NonEditableCombo")
    if (harness.app, harness.backend) == ("winforms", "uia2"):
        assert "No selectable item" in harness.refused("select", ref=combo, item="Item 2")
        pytest.skip("WinForms combo boxes expose no items over UIA2; only the refusal is checked.")
    harness.ok("select", ref=combo, item="Item 2")
    assert 'value="Item 2"' in harness.line(harness.snapshot(), "#NonEditableCombo")


def test_invoke(harness: Harness) -> None:
    """A button is pressed without the mouse."""
    if harness.app == "wpf":
        harness.ok("invoke", ref=harness.ref("InvokableButton"))
        harness.ok("wait_for", condition="name_contains", automation_id="InvokableButton", expected="Invoked")
    else:
        harness.ok("invoke", ref=harness.ref("button2"))


def test_unsupported_action_explains(harness: Harness) -> None:
    """A wrong action says what to try."""
    assert "cannot be toggled" in harness.refused("toggle", ref=harness.ref("TextBox"))


def test_find_element(harness: Harness) -> None:
    """Search by type and XPath; no match is not an error."""
    found = harness.ok("find_element", control_type="CheckBox", window_id=harness.window_id)
    assert found["total"] == 2
    xpath = harness.ok("find_element", xpath="//CheckBox[@AutomationId='SimpleCheckBox']", window_id=harness.window_id)
    assert xpath["elements"][0]["automation_id"] == "SimpleCheckBox"
    assert harness.ok("find_element", automation_id="nope", window_id=harness.window_id)["total"] == 0


def test_stale_and_unknown_refs(harness: Harness) -> None:
    """A newer snapshot replaces all refs."""
    harness.snapshot()
    old = harness.ref("SimpleCheckBox")
    harness.snapshot()
    for tool in ("toggle", "click", "get_properties"):
        assert "stale" in harness.refused(tool, ref=old)
    assert "snapshot" in harness.refused("invoke", ref="s999e1")
    assert "not a ref" in harness.refused("invoke", ref="SimpleCheckBox")


def test_screenshot(harness: Harness) -> None:
    """Window and element captures are PNGs of the right relative size."""
    sizes = []
    for arguments in ({"window_id": harness.window_id}, {"ref": harness.ref("SimpleCheckBox")}):
        block = harness.ok("screenshot", **arguments)
        image = Image.open(io.BytesIO(base64.b64decode(block.data)))
        assert image.format == "PNG" and len(set(image.convert("L").tobytes())) > 1
        sizes.append(image.size)
    assert sizes[1][0] < sizes[0][0] and sizes[1][1] < sizes[0][1]


def test_wait_times_out(harness: Harness) -> None:
    """An unmet condition reports a timeout."""
    started = time.monotonic()
    error = harness.refused(
        "wait_for", condition="exists", automation_id="nope", timeout_seconds=1, window_id=harness.window_id
    )
    assert "Timed out" in error and time.monotonic() - started < 15


def test_other_processes_refused(harness: Harness) -> None:
    """Nothing outside the allow-list can be launched, attached or captured."""
    assert "not on the allow-list" in harness.refused("launch_app", executable="notepad.exe")
    assert "not on the allow-list" in harness.refused("launch_app", executable=r"C:\Windows\System32\cmd.exe")
    assert "not on the allow-list" in harness.refused("attach_app", pid=os.getpid())
    assert "not on the allow-list" in harness.refused("close_app", pid=os.getpid(), force=True)
    shell = ctypes.windll.user32.GetShellWindow()
    assert "not an open window" in harness.refused("screenshot", window_id=shell)
    assert "not an open window" in harness.refused("snapshot", window_id=shell)


@pytest.mark.parametrize("backend", ["uia3", "uia2"])
def test_no_allow_list_refuses_launch(backend: str) -> None:
    """A server started without --allow-process does nothing."""
    path = app_path("wpf")
    for harness in connect(["--backend", backend]):
        assert "--allow-process" in harness.refused("launch_app", executable=str(path))
        assert harness.ok("list_windows") == []
