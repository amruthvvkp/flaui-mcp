"""Refs, pruning and caps."""

import pytest

from flaui_mcp.errors import StaleRefError
from flaui_mcp.refs import RefStore
from flaui_mcp.snapshot import Node, SnapshotOptions, render


def tree() -> Node:
    """A small window."""
    return Node(
        "Window",
        "Main",
        children=[
            Node("Pane", children=[Node("Button", "OK", "ok", children=[Node("Text", "OK")])]),
            Node("Edit", automation_id="box", states=('value="hi"',)),
            Node("Button", "Hidden", offscreen=True),
            Node("Text", "Label", enabled=False),
        ],
    )


def run(**options: object) -> str:
    """Render the sample tree."""
    refs = RefStore()
    return render(tree(), SnapshotOptions(**options), refs.add).text  # type: ignore[arg-type]


def test_default_output() -> None:
    """Anonymous panes and repeated labels collapse; offscreen elements are skipped."""
    assert run().splitlines() == [
        '- Window "Main" [s1e1]',
        '  - Button "OK" #ok [s1e2]',
        '  - Edit #box [s1e3] (value="hi")',
        '  - Text "Label" [s1e4] (disabled)',
    ]


def test_offscreen_and_filters() -> None:
    """Filters keep matches and their ancestors."""
    assert '"Hidden"' in run(include_offscreen=True)
    assert "Label" not in run(interactive_only=True)
    assert run(control_types=("button",)).count("\n") == 1
    assert "#box" in run(name_contains="BOX") and "OK" not in run(name_contains="BOX")


def test_depth() -> None:
    """Depth limits how far the walk goes."""
    assert run(depth=1).splitlines() == [
        '- Window "Main" [s1e1]',
        '  - Edit #box [s1e2] (value="hi")',
        '  - Text "Label" [s1e3] (disabled)',
    ]


@pytest.mark.parametrize("options", [{"max_elements": 2}, {"max_chars": 90}])
def test_caps_say_what_was_cut(options: dict[str, int]) -> None:
    """Capped output announces the cut and creates refs only for shown elements."""
    refs = RefStore()
    result = render(tree(), SnapshotOptions(**options), refs.add)
    assert result.omitted > 0 and "CUT" in result.text
    refs.get(f"s1e{result.shown}")
    with pytest.raises(StaleRefError, match="unknown"):
        refs.get(f"s1e{result.shown + 1}")


def test_refs_expire() -> None:
    """A new snapshot invalidates earlier refs; bad refs explain the format."""
    refs = RefStore()
    refs.new_snapshot()
    ref = refs.add("element")
    assert refs.get(ref) == "element"
    refs.new_snapshot()
    with pytest.raises(StaleRefError, match="stale.*snapshot"):
        refs.get(ref)
    with pytest.raises(StaleRefError, match="not a ref"):
        refs.get("button1")
