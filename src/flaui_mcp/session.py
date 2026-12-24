"""Server state and safety checks. All methods run on the single UI Automation thread."""

import logging
import ntpath
import time
from collections.abc import Callable
from typing import Any, Literal

from pydantic import BaseModel, Field

from flaui_mcp.errors import FlaUIMCPError, NotAllowedError, StaleRefError, UnsupportedActionError
from flaui_mcp.keys import parse_chord
from flaui_mcp.refs import RefStore
from flaui_mcp.safety import AllowList
from flaui_mcp.snapshot import SnapshotOptions, View, changes, clip, label, label_matches, render, view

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
    changes: str | None = None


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

    def __init__(self, backend: Any, allow: AllowList, system: Any, report_changes: bool = True) -> None:
        """Hold the collaborators.

        :param backend: :class:`flaui_mcp.adapter.Backend` or a test double.
        :param allow: Process allow-list.
        :param system: :mod:`flaui_mcp.win32` or a test double.
        :param report_changes: Say what changed after each action.
        """
        self.backend = backend
        self.allow = allow
        self.system = system
        self.refs = RefStore()
        self.apps: dict[int, Any] = {}
        self.current_pid = 0
        self.report_changes = report_changes
        self.views: dict[int, View] = {}
        #: Seconds to let the app redraw before reading what changed.
        self.settle = 0.2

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
        self.views.clear()
        if not (root_ref or options.include_offscreen) and options.depth >= SnapshotOptions().depth:
            self.views[window.window_id] = view(tree)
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
                    ref=self.refs.add(element, info.key),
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

    # -- what changed ---------------------------------------------------------

    def _tree(self, hwnd: int) -> Any:
        element = self.backend.from_handle(hwnd)
        self._require_pid(self.backend.info(element).pid)
        return self.backend.tree(element, self._allowed_pid, False, SnapshotOptions().depth)

    def _changes(self, hwnd: int, before: View, windows: set[int]) -> str:
        time.sleep(self.settle)
        now = self.windows()
        opened = [f'new window "{w.title}" (window_id {w.window_id})' for w in now if w.window_id not in windows]
        if hwnd not in {w.window_id for w in now}:
            self.views.pop(hwnd, None)
            return "\n".join(["the window closed", *opened])
        tree = self._tree(hwnd)
        text = changes(before, tree, self.refs.add)
        self.views[hwnd] = view(tree)
        return "\n".join([*opened, text])

    def _perform(self, hwnd: int, action: Callable[[], str]) -> ActionResult:
        """Run an action and report what it changed in its window."""
        before: View | None = None
        windows: set[int] = set()
        if self.report_changes and hwnd:
            try:
                windows = {w.window_id for w in self.windows()}
                before = self.views[hwnd] if hwnd in self.views else view(self._tree(hwnd))
            except Exception:
                logger.info("Could not read the window before the action", exc_info=True)
        foreground = self.system.foreground_window()
        result = self._done(action(), foreground)
        if before is not None:
            try:
                result.changes = self._changes(hwnd, before, windows)
            except Exception:
                # The action happened; failing to describe it must not look like a failed action.
                logger.info("Could not read the window after the action", exc_info=True)
                self.views.pop(hwnd, None)
                result.changes = "could not read changes; call snapshot"
        return result

    # -- approval text --------------------------------------------------------

    def _named(self, ref: str, description: str) -> tuple[Any, Any]:
        """Resolve a ref, refusing unless the description the person saw names that element."""
        element, info = self._element(ref)
        if not label_matches(description, info.control_type, info.name, info.automation_id):
            actual = label(info.control_type, info.name, info.automation_id)
            raise FlaUIMCPError(
                f"Nothing was done: element={clip(description)!r} does not match {ref}, which is {actual}. "
                f"Pass element={actual!r} if that is what you mean."
            )
        return element, info

    def _enabled(self, ref: str, description: str) -> tuple[Any, Any, str]:
        element, info = self._named(ref, description)
        if not info.enabled:
            raise FlaUIMCPError(f"The element {ref} is disabled.")
        return element, info, label(info.control_type, info.name, info.automation_id)

    # -- pattern actions ------------------------------------------------------

    def invoke(self, ref: str, description: str) -> ActionResult:
        """Invoke."""
        element, _, name = self._enabled(ref, description)

        def act() -> str:
            self.backend.invoke(element)
            return f"Invoked {name}."

        return self._perform(self._hwnd(element), act)

    def toggle(self, ref: str, description: str) -> ActionResult:
        """Toggle."""
        element, _, name = self._enabled(ref, description)
        return self._perform(self._hwnd(element), lambda: f"Toggled {name}; now {self.backend.toggle(element)}.")

    def select(self, ref: str, description: str, item: str) -> ActionResult:
        """Select an element or a named child."""
        element, _, name = self._enabled(ref, description)

        def act() -> str:
            selected = self.backend.select(element, item)
            return f"Selected {selected!r} in {name}." if item else f"Selected {name}."

        return self._perform(self._hwnd(element), act)

    def set_value(self, ref: str, description: str, value: str) -> ActionResult:
        """Set a value."""
        element, _, name = self._enabled(ref, description)
        if len(value) > MAX_TEXT:
            raise FlaUIMCPError(f"Value must be at most {MAX_TEXT} characters.")
        now: list[str | None] = []

        def act() -> str:
            self.backend.set_value(element, value)
            now.append(self.backend.value(element))
            return f"Set {name}." if now[0] is None else f"Set {name}; value is now {clip(now[0])!r}."

        result = self._perform(self._hwnd(element), act)
        if now[0] is not None and now[0] != value and not _same_number(now[0], value):
            result.warning = (
                "The control reports a different value than requested. It may use another scale, such as percent."
            )
        return result

    def scroll(self, ref: str, description: str, direction: str, amount: int) -> ActionResult:
        """Scroll with UIA patterns, falling back to the mouse wheel."""
        element, info = self._named(ref, description)
        name = label(info.control_type, info.name, info.automation_id)
        hwnd = self._hwnd(element)

        def act() -> str:
            if direction == "into_view":
                if not self.backend.scroll_into_view(element):
                    raise UnsupportedActionError("This element cannot scroll itself into view. Scroll its container.")
                return f"Scrolled {name} into view."
            node = element
            for _ in range(64):
                if node is None or not self._allowed_pid(self.backend.info(node).pid):
                    break
                if (position := self.backend.scroll(node, direction, amount)) is not None:
                    return f"Scrolled {direction} from {name}; now at {position:.0f}%."
                node = self.backend.parent(node)
            point = self._point(element, info)
            self.backend.wheel(point, direction, amount)
            return f"Turned the mouse wheel {direction} over {name}."

        return self._perform(hwnd, act)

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

    def _require_under_pointer(self, point: tuple[int, int], pid: int, what: str) -> None:
        if self.system.pid_at_point(*point) != pid:
            raise NotAllowedError(f"Refused {what}: another process's window covers that point.")

    def _point(self, element: Any, info: Any) -> tuple[int, int]:
        """Bring the element forward and return the point the mouse may use on it."""
        self._bring_forward(element, info.pid)
        point = self.backend.clickable_point(element)
        self._require_under_pointer(point, info.pid, "mouse input")
        self._require_foreground(info.pid)
        return point

    def click(self, ref: str, description: str, button: str) -> ActionResult:
        """Click with the real mouse, only if the target window is what is under the point."""
        element, info, name = self._enabled(ref, description)

        def act() -> str:
            self.backend.click(self._point(element, info), button)
            verb = {"left": "Clicked", "double": "Double-clicked", "right": "Right-clicked"}[button]
            return f"{verb} {name}."

        return self._perform(self._hwnd(element), act)

    def hover(self, ref: str, description: str) -> ActionResult:
        """Move the pointer over an element."""
        element, info = self._named(ref, description)

        def act() -> str:
            self.backend.hover(self._point(element, info))
            return f"Hovering over {label(info.control_type, info.name, info.automation_id)}."

        return self._perform(self._hwnd(element), act)

    def drag(self, ref: str, description: str, to_ref: str, to_description: str) -> ActionResult:
        """Drag one element onto another, checking both ends and again before the drop."""
        element, info, name = self._enabled(ref, description)
        target, target_info, target_name = self._enabled(to_ref, to_description)

        def act() -> str:
            self._bring_forward(element, info.pid)
            start = self.backend.clickable_point(element)
            end = self.backend.clickable_point(target)
            self._require_under_pointer(start, info.pid, "drag")
            self._require_under_pointer(end, target_info.pid, "drop")
            self._require_foreground(info.pid)

            def still_safe() -> bool:
                return self.system.pid_at_point(*end) == target_info.pid and self._allowed_pid(self._foreground_pid())

            if not self.backend.drag(start, end, still_safe):
                raise NotAllowedError("Drag cancelled: the drop point or foreground window changed to another process.")
            return f"Dragged {name} to {target_name}."

        return self._perform(self._hwnd(element), act)

    def _keyboard_target(self, ref: str, description: str) -> tuple[int, int, str]:
        """Focus the target and return its pid, window and label."""
        if ref:
            element, info, name = self._enabled(ref, description)
            self._bring_forward(element, info.pid)
            self.backend.focus(element)
            self._require_foreground(info.pid)
            return info.pid, self._hwnd(element), name
        if description:
            raise FlaUIMCPError("Give ref with element, or neither.")
        pid = self._foreground_pid()
        self._require_foreground(pid)
        return pid, self.system.foreground_window(), "the focused element"

    def _send(self, pid: int, pieces: list[Any], send: Callable[[Any], None]) -> None:
        for number, piece in enumerate(pieces):
            try:
                self._require_foreground(pid)
            except NotAllowedError as error:
                raise NotAllowedError(f"Stopped after {number} of {len(pieces)} parts. {error}") from error
            send(piece)

    def type_text(self, text: str, ref: str, description: str) -> ActionResult:
        """Type with the real keyboard in short chunks, rechecking the target before each."""
        if not text or len(text) > MAX_TEXT:
            raise FlaUIMCPError(f"Text must be 1 to {MAX_TEXT} characters.")
        pid, hwnd, name = self._keyboard_target(ref, description)
        chunks = [text[i : i + _CHUNK] for i in range(0, len(text), _CHUNK)]

        def act() -> str:
            self._send(pid, chunks, self.backend.type_text)
            return f"Typed {len(text)} characters into {name}."

        return self._perform(hwnd, act)

    def press_keys(self, keys: list[str], ref: str, description: str) -> ActionResult:
        """Press key chords in order."""
        chords = [parse_chord(chord) for chord in keys]
        if not chords or len(chords) > 20:
            raise FlaUIMCPError("Give 1 to 20 key chords.")
        pid, hwnd, name = self._keyboard_target(ref, description)

        def act() -> str:
            self._send(pid, chords, self.backend.press)
            return f"Pressed {', '.join(keys)} in {name}."

        return self._perform(hwnd, act)
