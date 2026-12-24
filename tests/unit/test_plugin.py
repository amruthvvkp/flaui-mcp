"""Skills and manifests must match the real server."""

import ast
import json
import re
from pathlib import Path
from typing import get_args

import anyio
from fakes import make_session
from mcp import Client

from flaui_mcp import __version__
from flaui_mcp.__main__ import ALLOW_ENV, parse_args
from flaui_mcp.server import Worker, build_server
from flaui_mcp.session import Condition

ROOT = Path(__file__).parents[2]
PLUGIN = ROOT / "plugins" / "flaui-mcp"
SKILLS = sorted(PLUGIN.glob("skills/*/SKILL.md"))
MANIFESTS = [PLUGIN / ".claude-plugin" / "plugin.json", PLUGIN / ".codex-plugin" / "plugin.json"]


def tools() -> dict:
    """The server's real tools by name."""

    async def run() -> dict:
        async with Client(build_server(Worker(lambda: make_session()[0]))) as client:
            return {tool.name: tool for tool in (await client.list_tools()).tools}

    return anyio.run(run)


def test_every_parameter_is_documented() -> None:
    """Each tool has a title, and each parameter a description."""
    for name, tool in tools().items():
        assert tool.title, name
        for parameter, schema in tool.input_schema["properties"].items():
            assert schema.get("description"), f"{name}.{parameter}"


def test_skill_tool_calls_match_the_server() -> None:
    """Every call in a tool-calls block names a real tool with real arguments."""
    real = tools()
    calls = 0
    for skill in SKILLS:
        for block in re.findall(r"```tool-calls\n(.*?)```", skill.read_text(encoding="utf-8"), re.S):
            for line in block.strip().splitlines():
                call = ast.parse(line, mode="eval").body
                assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and not call.args, line
                schema = real[call.func.id].input_schema
                arguments = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
                assert set(arguments) <= set(schema["properties"]), line
                assert set(schema.get("required", [])) <= set(arguments), line
                if "condition" in arguments:
                    assert arguments["condition"] in get_args(Condition), line
                calls += 1
    assert calls > 10


def test_skill_names_and_options_exist() -> None:
    """Inline snake_case names are tools or parameters; command line options parse."""
    real = tools()
    known = set(real) | {p for t in real.values() for p in t.input_schema["properties"]} | {"allow_process"}
    for skill in SKILLS:
        text = skill.read_text(encoding="utf-8")
        assert text.startswith(f"---\nname: {skill.parent.name}\ndescription: "), skill
        for word in re.findall(r"`([a-z]+(?:_[a-z]+)+)`", text):
            assert word in known, f"{skill.parent.name}: {word}"
        for option in re.findall(r"`(--[a-z-]+)(?: ([a-z0-9]+))?`", text):
            parse_args(["--allow-process", "app.exe", option[0], option[1] or "app.exe"])


def test_manifests() -> None:
    """Versions, the server pin and marketplace paths agree."""
    for path in MANIFESTS:
        assert json.loads(path.read_text(encoding="utf-8"))["version"] == __version__, path
    assert f'version = "{__version__}"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    claude = json.loads(MANIFESTS[0].read_text(encoding="utf-8"))["mcpServers"]["flaui"]
    codex = json.loads((PLUGIN / "codex.mcp.json").read_text(encoding="utf-8"))["mcpServers"]["flaui"]
    assert claude["args"] == codex["args"] and f"@v{__version__}" in claude["args"][1]
    assert list(claude["env"]) == codex["env_vars"] == [ALLOW_ENV]
    for marketplace in (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json"):
        source = json.loads((ROOT / marketplace).read_text(encoding="utf-8"))["plugins"][0]["source"]
        assert (ROOT / (source if isinstance(source, str) else source["path"])).resolve() == PLUGIN.resolve()


def test_allow_list_from_environment(monkeypatch) -> None:  # noqa: ANN001
    """The environment variable adds to the command line."""
    monkeypatch.setenv(ALLOW_ENV, "a.exe; b.exe;")
    assert parse_args(["--allow-process", "c.exe"])[1].names == {"a.exe", "b.exe", "c.exe"}
    monkeypatch.setenv(ALLOW_ENV, "")
    assert not parse_args([])[1]
