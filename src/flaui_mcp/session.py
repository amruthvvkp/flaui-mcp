"""Server state and safety checks. All methods run on the single UI Automation thread."""

import logging
import ntpath
from collections.abc import Callable
from typing import Any, Literal

from pydantic import BaseModel, Field

from flaui_mcp.errors import FlaUIMCPError, NotAllowedError, StaleRefError
from flaui_mcp.keys import parse_chord
from flaui_mcp.refs import RefStore
from flaui_mcp.safety import AllowList
from flaui_mcp.snapshot import SnapshotOptions, clip, render

logger = logging.getLogger(__name__)

MAX_TEXT = 2000
_CHUNK = 16

Condition = Literal[
    "exists", "not_exists", "enabled", "disabled", "name_contains", "value_equals", "checked", "unchecked"
]


class Locator(BaseModel):
    """How to find an element; all given fields must match."""

    automation_id: str = Field("", description="Exact AutomationId.")
    name: str = Field("", description="Exact name.")
    control_type: str = Field("", description="Control type, e.g. Button.")
    xpath: str = Field("", description="XPath from the window; used alone.")

    def empty(self) -> bool:
        """Return whether nothing was given."""
        return not (self.automation_id or self.name or self.control_type or self.xpath)


class WindowInfo(BaseModel):
    """A top-level window of an allowed process."""

    window_id: int
    title: str
    pid: int
    process: str


class AppInfo(BaseModel):
    """A launched or attached application."""

    pid: int
    process: str
    windows: list[WindowInfo]


class ActionResult(BaseModel):
    """Outcome of an action."""

    message: str
    warning: str | None = None


class FoundElement(BaseModel):
    """One find_element match."""

    ref: str
    control_type: str
    name: str
    automation_id: str
    enabled: bool
    offscreen: bool


class FindResult(BaseModel):
    """find_element matches."""

    total: int
    elements: list[FoundElement]


class ElementProperties(BaseModel):
    """Properties of one element."""

    name: str
    automation_id: str
    control_type: str
    class_name: str
    enabled: bool
    offscreen: bool
    bounds: tuple[int, int, int, int] = Field(description="left, top, right, bottom in screen pixels")
    value: str | None
    states: list[str]
    patterns: list[str]
    process: str


def _same_number(left: str, right: str) -> bool:
    try:
        return float(left) == float(right)
    except ValueError:
        return False


class Session:
    """Refs, launched applications and the checks in front of every action."""

    def __init__(self, backend: Any, allow: AllowList, system: Any) -> None:
        """Hold the collaborators.

        :param backend: :class:`flaui_mcp.adapter.Backend` or a test double.
        :param allow: Process allow-list.
        :param system: :mod:`flaui_mcp.win32` or a test double.
        """
        self.backend = backend
        self.allow = allow
        self.system = system
        self.refs = RefStore()
        self.apps: dict[int, Any] = {}
        self.current_pid = 0

    # -- checks ---------------------------------------------------------------

    def _process_name(self, pid: int) -> str:
        return ntpath.basename(self.system.process_path(pid) or "?")

    def _allowed_pid(self, pid: int) -> bool:
        return self.allow.allows(self.system.process_path(pid))

    def _require_pid(self, pid: int) -> None:
        self.allow.require(self.system.process_path(pid))

    def _check(self, element: Any) -> Any:
        """Require that the element exists and belongs to an allowed process; return its info."""
        if not self.backend.alive(element):
            raise StaleRefError("The element is gone. Call snapshot again.")
        info = self.backend.info(element)
        self._require_pid(info.pid)
        return info

    def _element(self, ref: str) -> tuple[Any, Any]:
        element = self.refs.get(ref)
        return element, self._check(element)

    def _hwnd(self, element: Any) -> int:
        """Return the top-level window containing an element."""
        node = element
        for _ in range(64):
            if node is None:
                break
            if hwnd := self.backend.info(node).hwnd:
                return self.system.root_window(hwnd)
            node = self.backend.parent(node)
        raise FlaUIMCPError("The element has no window.")

    def _done(self, message: str, before: int | None = None) -> ActionResult:
        """Report success, warning if the action moved focus to a process that is not allowed."""
        hwnd = self.system.foreground_window()
        warning = None
        if before is not None and hwnd and hwnd != before and not self._allowed_pid(self.system.window_pid(hwnd)):
            warning = "The action moved focus to a process that is not allowed; real input to it is refused."
        return ActionResult(message=message, warning=warning)

    # -- applications and windows ---------------------------------------------

    def windows(self) -> list[WindowInfo]:
        """Return visible windows of allowed processes."""
        return [
            WindowInfo(window_id=w.hwnd, title=clip(w.title), pid=w.pid, process=self._process_name(w.pid))
            for w in self.system.top_windows()
            if self._allowed_pid(w.pid)
        ]

    def _app_info(self, pid: int) -> AppInfo:
        return AppInfo(pid=pid, process=self._process_name(pid), windows=[w for w in self.windows() if w.pid == pid])

    def launch(self, executable: str, arguments: list[str]) -> AppInfo:
        """Launch an allowed executable."""
        path = self.allow.resolve_launch(executable)
        app = self.backend.launch(path, arguments)
        pid = app.process_id
        self.apps[pid] = app
        self._require_pid(pid)
        self.current_pid = pid
        try:
            self.backend.wait_for_window(app)
        except Exception:
            logger.info("No main window yet for pid %s", pid, exc_info=True)
        return self._app_info(pid)

    def attach(self, process_name: str, pid: int) -> AppInfo:
        """Attach to a running allowed process by id or executable name."""
        if not pid:
            if not process_name:
                raise FlaUIMCPError("Give pid or process_name.")
            wanted = process_name.lower().removesuffix(".exe")
            matches = sorted({w.pid for w in self.windows() if w.process.lower().removesuffix(".exe") == wanted})
            if not matches:
                raise FlaUIMCPError(f"No allowed window found for '{process_name}'. Is it running and allowed?")
            if len(matches) > 1:
                raise FlaUIMCPError(f"Several processes match '{process_name}': pids {matches}. Pass pid.")
            pid = matches[0]
        self._require_pid(pid)
        self.apps.setdefault(pid, self.backend.attach(pid))
        self.current_pid = pid
        return self._app_info(pid)

    def target_pid(self, pid: int) -> tuple[int, str]:
        """Resolve which application close_app means, and its process name."""
        pid = pid or self.current_pid
        if not pid:
            raise FlaUIMCPError("No application to close. Pass pid from launch_app, attach_app or list_windows.")
        self._require_pid(pid)
        return pid, self._process_name(pid)

    def close(self, pid: int, force: bool) -> ActionResult:
        """Close an allowed application, killing it only when ``force``."""
        pid, name = self.target_pid(pid)
        app = self.apps.get(pid) or self.backend.attach(pid)
        closed = self.backend.close(app, force)
        if not closed and not force:
            return self._done(f"{name} did not close; it may be showing a dialog. Snapshot it, or pass force=true.")
        self.apps.pop(pid, None)
        if self.current_pid == pid:
            self.current_pid = 0
        return self._done(f"Closed {name}." if closed else f"Killed {name}.")

    def _window(self, window_id: int) -> tuple[Any, WindowInfo]:
        windows = self.windows()
        if window_id:
            chosen = next((w for w in windows if w.window_id == window_id), None)
            if chosen is None:
                raise NotAllowedError(f"Window {window_id} is not an open window of an allowed process.")
        else:
            foreground = self.system.foreground_window()
            mine = [w for w in windows if w.pid == self.current_pid] or windows
            if not mine:
                raise FlaUIMCPError("No window of an allowed process is open. Use launch_app or attach_app.")
            chosen = next((w for w in mine if w.window_id == foreground), None) or max(
                mine, key=lambda w: bool(w.title)
            )
        element = self.backend.from_handle(chosen.window_id)
        self._require_pid(self.backend.info(element).pid)
        return element, chosen

    def _root(self, ref: str, window_id: int) -> Any:
        return self._element(ref)[0] if ref else self._window(window_id)[0]

    # -- reading --------------------------------------------------------------

    def snapshot(self, root_ref: str, window_id: int, options: SnapshotOptions) -> str:
        """Return the pruned tree and start a new ref generation."""
        if root_ref:
            root, where = self._element(root_ref)[0], f"under {root_ref}"
        else:
            root, window = self._window(window_id)
            where = f'window "{window.title}" (id {window.window_id}, {window.process})'
        tree = self.backend.tree(root, self._allowed_pid, options.include_offscreen, options.depth)
        self.refs.new_snapshot()
        rendered = render(tree, options, self.refs.add)
        return f"snapshot s{self.refs.generation} | {where} | {rendered.shown} elements\n{rendered.text}"

    def find(self, locator: Locator, root_ref: str, window_id: int, limit: int) -> FindResult:
        """Find elements and give each a ref in the current snapshot generation."""
        if locator.empty():
            raise FlaUIMCPError("Give automation_id, name, control_type or xpath.")
        root = self._root(root_ref, window_id)
        matches = self.backend.find(root, locator.automation_id, locator.name, locator.control_type, locator.xpath)
        found: list[FoundElement] = []
        allowed = []
        for element in matches:
            info = self.backend.info(element)
            if self._allowed_pid(info.pid):
                allowed.append((element, info))
        for element, info in allowed[:limit]:
            found.append(
                FoundElement(
                    ref=self.refs.add(element),
                    control_type=info.control_type,
                    name=clip(info.name),
                    automation_id=info.automation_id,
                    enabled=info.enabled,
                    offscreen=info.offscreen,
                )
            )
        return FindResult(total=len(allowed), elements=found)

    def properties(self, ref: str) -> ElementProperties:
        """Return details of one element."""
        element, info = self._element(ref)
        return ElementProperties(
            name=info.name[:500],
            automation_id=info.automation_id,
            control_type=info.control_type,
            class_name=info.class_name,
            enabled=info.enabled,
            offscreen=info.offscreen,
            bounds=info.rect,
            value=None if (value := self.backend.value(element)) is None else value[:4000],
            states=list(self.backend.states(element)),
            patterns=self.backend.patterns(element),
            process=self._process_name(info.pid),
        )

    def screenshot(self, ref: str, window_id: int) -> bytes:
        """Return a PNG of one window or element."""
        element = self._root(ref, window_id)
        info = self._check(element)
        hwnd = self._hwnd(element)
        self._require_pid(self.system.window_pid(hwnd))
        try:
            return self.system.capture_window(hwnd, info.rect if ref else None)
        except OSError as error:
            raise FlaUIMCPError(f"Screenshot failed: {error}") from error

    def check(self, condition: str, expected: str, ref: str, locator: Locator, window_id: int) -> bool:
        """Evaluate a wait_for condition once."""
        if ref:
            element = self.refs.get(ref)
            if not self.backend.alive(element):
                return condition == "not_exists"
            elements = [element]
        else:
            if locator.empty():
                raise FlaUIMCPError("Give ref or a locator.")
            root = self._window(window_id)[0]
            elements = self.backend.find(root, locator.automation_id, locator.name, locator.control_type, locator.xpath)
        if condition == "not_exists":
            return not elements
        if not elements:
            return False
        info = self._check(elements[0])
        match condition:
            case "exists":
                return True
            case "enabled":
                return info.enabled
            case "disabled":
                return not info.enabled
            case "name_contains":
                return expected.lower() in info.name.lower()
            case "value_equals":
                return self.backend.value(elements[0]) == expected
            case _:
                return condition in self.backend.states(elements[0])

    # -- pattern actions ------------------------------------------------------

    def _act(self, ref: str) -> tuple[Any, str]:
        element, info = self._element(ref)
        if not info.enabled:
            raise FlaUIMCPError(f"The element {ref} is disabled.")
        return element, f"{info.control_type} {clip(info.name)!r}"

    def invoke(self, ref: str) -> ActionResult:
        """Invoke."""
        element, label = self._act(ref)
        before = self.system.foreground_window()
        self.backend.invoke(element)
        return self._done(f"Invoked {label}.", before)

    def toggle(self, ref: str) -> ActionResult:
        """Toggle."""
        element, label = self._act(ref)
        before = self.system.foreground_window()
        state = self.backend.toggle(element)
        return self._done(f"Toggled {label}; now {state}.", before)

    def select(self, ref: str, item: str) -> ActionResult:
        """Select an element or a named child."""
        element, label = self._act(ref)
        selected = self.backend.select(element, item)
        return self._done(f"Selected {selected!r} in {label}." if item else f"Selected {label}.")

    def set_value(self, ref: str, value: str) -> ActionResult:
        """Set a value."""
        element, label = self._act(ref)
        if len(value) > MAX_TEXT:
            raise FlaUIMCPError(f"Value must be at most {MAX_TEXT} characters.")
        before = self.system.foreground_window()
        self.backend.set_value(element, value)
        now = self.backend.value(element)
        result = self._done(f"Set {label}." if now is None else f"Set {label}; value is now {clip(now)!r}.", before)
        if now is not None and now != value and not _same_number(now, value):
            result.warning = (
                "The control reports a different value than requested. It may use another scale, such as percent."
            )
        return result

    # -- real input -----------------------------------------------------------

    def _foreground_pid(self) -> int:
        return self.system.window_pid(self.system.foreground_window())

    def _require_foreground(self, pid: int) -> None:
        """Refuse real input unless ``pid`` owns the foreground window and keyboard focus is allowed."""
        self._require_pid(pid)
        owner = self._foreground_pid()
        if owner != pid:
            raise NotAllowedError(
                f"Refused real input: the foreground window belongs to {self._process_name(owner)}, "
                f"not {self._process_name(pid)}. Nothing was sent to it."
            )
        focused = self.backend.focused_pid()
        if focused and not self._allowed_pid(focused):
            raise NotAllowedError("Refused real input: keyboard focus is in a process that is not allowed.")

    def _bring_forward(self, element: Any, pid: int) -> None:
        self.system.bring_to_front(self._hwnd(element))
        if self._foreground_pid() != pid:
            self.backend.focus(element)
        self._require_foreground(pid)

    def click(self, ref: str, button: str) -> ActionResult:
        """Click with the real mouse, only if the target window is what is under the point."""
        element, info = self._element(ref)
        if not info.enabled:
            raise FlaUIMCPError(f"The element {ref} is disabled.")
        self._bring_forward(element, info.pid)
        point = self.backend.clickable_point(element)
        if self.system.pid_at_point(*point) != info.pid:
            raise NotAllowedError("Refused click: another process's window covers that point.")
        self._require_foreground(info.pid)
        before = self.system.foreground_window()
        self.backend.click(point, button)
        verb = {"left": "Clicked", "double": "Double-clicked", "right": "Right-clicked"}[button]
        return self._done(f"{verb} {info.control_type} {clip(info.name)!r}.", before)

    def _keyboard_target(self, ref: str) -> int:
        if ref:
            element, info = self._element(ref)
            self._bring_forward(element, info.pid)
            self.backend.focus(element)
            pid = info.pid
        else:
            pid = self._foreground_pid()
        self._require_foreground(pid)
        return pid

    def _send(self, pid: int, pieces: list[Any], send: Callable[[Any], None]) -> None:
        for number, piece in enumerate(pieces):
            try:
                self._require_foreground(pid)
            except NotAllowedError as error:
                raise NotAllowedError(f"Stopped after {number} of {len(pieces)} parts. {error}") from error
            send(piece)

    def type_text(self, text: str, ref: str) -> ActionResult:
        """Type with the real keyboard in short chunks, rechecking the target before each."""
        if not text or len(text) > MAX_TEXT:
            raise FlaUIMCPError(f"Text must be 1 to {MAX_TEXT} characters.")
        pid = self._keyboard_target(ref)
        chunks = [text[i : i + _CHUNK] for i in range(0, len(text), _CHUNK)]
        before = self.system.foreground_window()
        self._send(pid, chunks, self.backend.type_text)
        return self._done(f"Typed {len(text)} characters.", before)

    def press_keys(self, keys: list[str], ref: str) -> ActionResult:
        """Press key chords in order."""
        chords = [parse_chord(chord) for chord in keys]
        if not chords or len(chords) > 20:
            raise FlaUIMCPError("Give 1 to 20 key chords.")
        pid = self._keyboard_target(ref)
        before = self.system.foreground_window()
        self._send(pid, chords, self.backend.press)
        return self._done(f"Pressed {', '.join(keys)}.", before)
