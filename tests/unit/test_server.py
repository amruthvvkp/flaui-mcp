"""Tool schemas, error messages and close confirmation over an in-memory client."""

import anyio
import pytest
from fakes import APP, make_session
from mcp import Client
from mcp.types import ElicitResult

from flaui_mcp.server import Worker, build_server

TOOLS = (
    "attach_app click close_app double_click drag find_element get_properties hover invoke launch_app list_windows "
    "press_keys right_click screenshot scroll select set_value snapshot toggle type_text wait_for"
).split()


def server(confirm_close: bool = False) -> tuple:
    """Server over a fake session."""
    session, backend, _ = make_session()
    return build_server(Worker(lambda: session), confirm_close), backend


def test_tool_list() -> None:
    """All control tools exist with short descriptions; injected parameters are hidden."""

    async def run() -> None:
        async with Client(server()[0]) as client:
            tools = {tool.name: tool for tool in (await client.list_tools()).tools}
        assert sorted(tools) == TOOLS
        assert all(tool.description and len(tool.description) <= 80 for tool in tools.values())
        assert "confirmation" not in tools["close_app"].input_schema["properties"]

    anyio.run(run)


def test_errors_reach_the_agent() -> None:
    """Refusals and invalid arguments come back as readable tool errors."""

    async def run() -> None:
        async with Client(server()[0]) as client:
            stale = await client.call_tool("invoke", {"element": "Button", "ref": "s9e1"})
            assert stale.is_error and "snapshot" in stale.content[0].text
            bad = await client.call_tool("snapshot", {"depth": 0})
            assert bad.is_error
            typo = await client.call_tool("snapshot", {"root": "s1e1"})
            assert typo.is_error and "root_ref" in typo.content[0].text

    anyio.run(run)


@pytest.mark.parametrize("mode", ["legacy", "auto"])
@pytest.mark.parametrize("answer", [True, False])
def test_close_confirmation(mode: str, answer: bool) -> None:
    """With --confirm-close the person decides."""
    mcp, backend = server(confirm_close=True)

    async def reply(context: object, params: object) -> ElicitResult:
        return ElicitResult(action="accept", content={"confirm": answer})

    async def run() -> None:
        async with Client(mcp, mode=mode, elicitation_callback=reply) as client:
            result = await client.call_tool("close_app", {"pid": APP})
        assert result.is_error is not answer

    anyio.run(run)
    assert backend.log == ([("close", False)] if answer else [])


def test_close_refused_when_client_cannot_ask() -> None:
    """Without elicitation support, a confirmed close never happens."""
    mcp, backend = server(confirm_close=True)

    async def run() -> None:
        async with Client(mcp) as client:
            try:
                result = await client.call_tool("close_app", {"pid": APP})
            except Exception:
                return
            assert result.is_error

    anyio.run(run)
    assert backend.log == []
