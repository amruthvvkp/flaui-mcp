"""The publish guard."""

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "check_publishable", Path(__file__).parents[2] / "scripts" / "check_publishable.py"
)
assert _spec and _spec.loader
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)


def test_git_source_blocks_publishing() -> None:
    """A source override or an unpinned wrapper is refused; the released pin passes."""
    pinned = {"project": {"dependencies": ["flaui-uiautomation-wrapper >= 1.0.0"]}}
    assert check.problems(pinned) == []
    sources = {"tool": {"uv": {"sources": {"flaui-uiautomation-wrapper": {"git": "x"}}}}}
    assert len(check.problems(pinned | sources)) == 1
    assert check.problems({"project": {"dependencies": ["flaui-uiautomation-wrapper"]}})
