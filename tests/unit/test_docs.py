"""The documentation must match the real server."""

import importlib.util
import re
import tomllib
from pathlib import Path

import anyio
import pytest

from flaui_mcp.__main__ import parse_args

ROOT = Path(__file__).parents[2]
DOCS = ROOT / "docs"
GENERATED = {"control/tools.md", "changelog.md"}

_spec = importlib.util.spec_from_file_location("build_tools_page", ROOT / "scripts" / "build_tools_page.py")
assert _spec and _spec.loader
page = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(page)

TOOLS = {tool.name: tool for tool in anyio.run(page.list_tools)}
WRITTEN = [p for p in sorted(DOCS.rglob("*.md")) if p.relative_to(DOCS).as_posix() not in GENERATED]


def nav_paths(nav: list) -> list[str]:
    """Every page path in the navigation."""
    found: list[str] = []
    for entry in nav:
        for value in entry.values():
            found += nav_paths(value) if isinstance(value, list) else [value]
    return found


def test_tools_page_covers_every_tool_and_argument() -> None:
    """The generated reference leaves nothing out."""
    text = page.render(list(TOOLS.values()))
    for name, tool in TOOLS.items():
        section = text.split(f"## `{name}` ")[1].split("\n## ")[0]
        for argument in tool.input_schema["properties"]:
            assert f"| `{argument}` |" in section, f"{name}.{argument}"


def test_real_input_tools_are_marked() -> None:
    """A reader must be able to trust the kind column."""
    marked = {name for name, tool in TOOLS.items() if page.kind(tool) == "Real input"}
    assert marked == {"click", "double_click", "right_click", "hover", "drag", "type_text", "press_keys"}


def test_every_page_is_in_the_navigation() -> None:
    """No page is orphaned and no entry is missing."""
    nav = tomllib.loads((ROOT / "zensical.toml").read_text(encoding="utf-8"))["project"]["nav"]
    assert set(nav_paths(nav)) == {p.relative_to(DOCS).as_posix() for p in WRITTEN} | GENERATED


def test_options_page_lists_every_option(capsys: pytest.CaptureFixture[str]) -> None:
    """The options table and the command line agree."""
    with pytest.raises(SystemExit):
        parse_args(["--help"])
    real = set(re.findall(r"(--[a-z-]+)", capsys.readouterr().out)) - {"--help"}
    rows = re.findall(r"^\| `(--[a-z-]+)", (DOCS / "options.md").read_text(encoding="utf-8"), re.M)
    assert set(rows) == real


@pytest.mark.parametrize("path", WRITTEN, ids=lambda p: p.stem)
def test_names_in_pages_exist(path: Path) -> None:
    """Inline snake_case names are tools or arguments; the plans may name other things."""
    known = set(TOOLS) | {a for t in TOOLS.values() for a in t.input_schema["properties"]} | {"save_button"}
    for word in re.findall(r"`([a-z]+(?:_[a-z]+)+)`", path.read_text(encoding="utf-8")):
        assert word in known or path.name == "playwright-mcp-comparison.md", word
