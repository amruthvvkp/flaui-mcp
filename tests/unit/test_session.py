"""Safety checks in front of every action, without a desktop."""

import pytest
from fakes import APP, OTHER, Element, make_session

from flaui_mcp.errors import FlaUIMCPError, NotAllowedError, StaleRefError
from flaui_mcp.session import Locator
from flaui_mcp.snapshot import SnapshotOptions

OK = 'Button "OK"'


def test_windows_hide_other_processes() -> None:
    """Only allowed processes are listed or readable."""
    session, _, _ = make_session()
    assert [w.pid for w in session.windows()] == [APP]
    with pytest.raises(NotAllowedError):
        session.screenshot("", 2)


def test_no_list_refuses_everything() -> None:
    """Deny by default."""
    session, backend, _ = make_session(())
    assert session.windows() == []
    ref = session.refs.add(Element())
    for action in (
        lambda: session.invoke(ref, OK),
        lambda: session.type_text("x", "", ""),
        lambda: session.close(APP, True),
    ):
        with pytest.raises(NotAllowedError):
            action()
    assert backend.log == []


def test_ref_into_other_process_refused() -> None:
    """Every ref use rechecks the owning process."""
    session, backend, _ = make_session()
    ref = session.refs.add(Element(OTHER, 2))
    with pytest.raises(NotAllowedError, match="other.exe"):
        session.invoke(ref, OK)
    with pytest.raises(NotAllowedError):
        session.click(ref, OK, "left")
    assert backend.log == []


def test_gone_element_is_stale() -> None:
    """A removed element asks for a new snapshot."""
    session, _, _ = make_session()
    element = Element()
    ref = session.refs.add(element)
    element.gone = True
    with pytest.raises(StaleRefError, match="snapshot"):
        session.invoke(ref, OK)
    assert session.check("not_exists", "", ref, Locator(), 0)


def test_click_refused_when_covered_or_not_foreground() -> None:
    """No mouse input unless the target is in front and under the pointer."""
    session, backend, system = make_session()
    ref = session.refs.add(Element())
    system.point_pid = OTHER
    with pytest.raises(NotAllowedError, match="covers"):
        session.click(ref, OK, "left")
    system.point_pid, system.foreground, system.can_focus = APP, 2, False
    with pytest.raises(NotAllowedError, match="foreground"):
        session.click(ref, OK, "left")
    assert backend.log == []


def test_typing_stops_when_focus_moves() -> None:
    """Focus is rechecked between chunks."""
    session, backend, _ = make_session()
    backend.steal_focus_after_typing = True
    with pytest.raises(NotAllowedError, match="Stopped after 1 of 3"):
        session.type_text("a" * 40, "", "")
    assert backend.log == ["a" * 16]


def test_typing_without_ref_needs_allowed_foreground() -> None:
    """Keys never go to whatever else is in front."""
    session, backend, system = make_session()
    system.foreground = 2
    with pytest.raises(NotAllowedError):
        session.press_keys(["enter"], "", "")
    assert backend.log == []


def test_argument_validation() -> None:
    """Bad arguments are explained."""
    session, _, _ = make_session()
    with pytest.raises(FlaUIMCPError, match="1 to 2000"):
        session.type_text("", "", "")
    with pytest.raises(FlaUIMCPError, match="Give automation_id"):
        session.find(Locator(), "", 0, 5)
    with pytest.raises(FlaUIMCPError, match="No application"):
        session.close(0, False)


def test_changes_are_reported_and_refs_stay_valid() -> None:
    """The action says what differs; the changed element keeps its ref."""
    session, _, _ = make_session()
    session.snapshot("", 0, SnapshotOptions())
    ref = "s1e2"
    result = session.toggle(ref, 'Button "OK"')
    assert result.changes == '~ CheckBox "OK" #ok [s1e2] (checked)'
    assert session.refs.get(ref) is not None and session.refs.generation == 1
    session.report_changes = False
    assert session.toggle(ref, 'Button "OK"').changes is None


@pytest.mark.parametrize("wrong", ['Button "Cancel"', "Button", "Button #ok", 'CheckBox "OK"', ""])
def test_wrong_description_does_nothing(wrong: str) -> None:
    """What the person approved must be what is acted on."""
    session, backend, _ = make_session()
    ref = session.refs.add(Element())
    for action in (lambda: session.invoke(ref, wrong), lambda: session.drag(ref, OK, ref, wrong)):
        with pytest.raises(FlaUIMCPError, match='which is Button "OK"'):
            action()
    assert backend.log == []


def test_new_tools_are_guarded() -> None:
    """Scroll, drag and hover check every element they touch, including the drop target."""
    session, backend, system = make_session()
    here, elsewhere = session.refs.add(Element()), session.refs.add(Element(OTHER, 2))
    for action in (
        lambda: session.scroll(elsewhere, OK, "down", 1),
        lambda: session.hover(elsewhere, OK),
        lambda: session.drag(here, OK, elsewhere, OK),
        lambda: session.drag(elsewhere, OK, here, OK),
    ):
        with pytest.raises(NotAllowedError):
            action()
    system.point_pid = OTHER
    for action in (lambda: session.hover(here, OK), lambda: session.scroll(here, OK, "down", 1)):
        with pytest.raises(NotAllowedError, match="covers"):
            action()
    assert backend.log == []


def test_drag_cancelled_when_drop_point_changes() -> None:
    """A window appearing over the target stops the drop."""
    session, backend, system = make_session()
    ref = session.refs.add(Element())
    backend.on_drag_move = lambda: setattr(system, "point_pid", OTHER)
    with pytest.raises(NotAllowedError, match="cancelled"):
        session.drag(ref, OK, ref, OK)
    assert backend.log == ["drag cancelled"]


def test_scroll_falls_back_to_the_wheel() -> None:
    """Without a scroll pattern the guarded wheel is used."""
    session, backend, _ = make_session()
    ref = session.refs.add(Element())
    assert "wheel" in session.scroll(ref, OK, "down", 2).message
    assert backend.log == [("wheel", "down", 2)]
