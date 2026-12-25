"""The beta version picker."""

import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location("next_beta", Path(__file__).parents[2] / "scripts" / "next_beta.py")
assert _spec and _spec.loader
picker = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(picker)


@pytest.mark.parametrize(
    ("project", "released", "expected"),
    [
        ("0.1.0", [], "0.1.0b1"),
        ("0.1.0", ["0.1.0b1", "0.1.0b10", "0.1.0b2"], "0.1.0b11"),
        ("0.1.0", ["0.1.0b3", "0.1.0"], "0.1.1b1"),
        ("0.2.0", ["0.1.0", "0.1.1b4"], "0.2.0b1"),
        ("0.1.0", ["0.1.0", "0.1.1b1", "0.1.0.dev5"], "0.1.1b2"),
    ],
)
def test_next_beta(project: str, released: list[str], expected: str) -> None:
    """A beta is always newer than the latest stable release and never reused."""
    assert picker.next_beta(picker.next_series(project, released), released) == expected
