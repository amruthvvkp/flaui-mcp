"""The only module that calls the FlaUI wrapper. API changes in the wrapper are absorbed here.

Every function must run on the single UI Automation thread.
"""

import logging
import subprocess
import time
from typing import Any

from flaui.lib.pythonnet_bridge import setup_pythonnet_bridge

setup_pythonnet_bridge()

from collections.abc import Callable  # noqa: E402

from flaui.core.application import Application  # noqa: E402
from flaui.core.automation_elements import AutomationElement  # noqa: E402
from flaui.core.cache_request import CacheRequest  # noqa: E402
from FlaUI.Core.Conditions import PropertyCondition as CSPropertyCondition  # noqa: E402
from FlaUI.Core.Conditions import TrueCondition as CSTrueCondition  # noqa: E402
from FlaUI.Core.Definitions import ScrollAmount as CSScrollAmount  # noqa: E402
from flaui.core.definitions import AutomationElementMode, ControlType, TreeScope  # noqa: E402
from flaui.core.input import Keyboard, Mouse, Wait  # noqa: E402
from flaui.lib.enums import UIAutomationTypes  # noqa: E402
from flaui.lib.system.drawing import Point  # noqa: E402
from flaui.modules.automation import Automation  # noqa: E402

from flaui_mcp.adapter_types import Info  # noqa: E402
from flaui_mcp.errors import FlaUIMCPError, UnsupportedActionError  # noqa: E402
from flaui_mcp.snapshot import Node  # noqa: E402

logger = logging.getLogger(__name__)

_TOGGLE = {"On": "checked", "Off": "unchecked", "Indeterminate": "indeterminate", "1": "checked", "0": "unchecked"}
_EXPAND = {"Collapsed": "collapsed", "Expanded": "expanded", "PartiallyExpanded": "expanded"}
_MAX_TREE_NODES = 20000


def _value(prop: Any, default: Any) -> Any:
    """Read a FlaUI AutomationProperty, returning ``default`` when unsupported."""
    try:
        value = prop.ValueOrDefault
    except Exception:
        return default
    return default if value is None else value


def _key(properties: Any) -> tuple[int, ...]:
    """Return the runtime id, which stays the same while an element exists."""
    try:
        return tuple(int(part) for part in _value(properties.RuntimeId, []))
    except Exception:
        return ()


def _pattern(element: Any, name: str) -> Any:
    """Return a C# pattern object or None."""
    try:
        return getattr(element.raw_element.Patterns, name).PatternOrDefault
    except Exception:
        return None


class Backend:
    """UI Automation through the wrapper, using UIA2 or UIA3."""

    def __init__(self, backend: str) -> None:
        """Create the automation object.

        :param backend: ``uia2`` or ``uia3``.
        """
        kind = UIAutomationTypes.UIA2 if backend == "uia2" else UIAutomationTypes.UIA3
        self.automation = Automation(kind)

    # -- applications ---------------------------------------------------------

    def launch(self, path: str, arguments: list[str]) -> Application:
        """Start an executable."""
        return Application.launch_new(path, subprocess.list2cmdline(arguments) if arguments else None)

    def attach(self, pid: int) -> Application:
        """Attach to a running process."""
        return Application.attach_to(pid)

    def wait_for_window(self, app: Application, timeout_ms: int = 10000) -> None:
        """Wait until the application has a main window."""
        self.automation.timeout = timeout_ms
        app.get_main_window(self.automation)

    def close(self, app: Application, force: bool) -> bool:
        """Close an application; kill it only when ``force``."""
        return bool(app.close(kill_if_close_fails=force))

    # -- elements -------------------------------------------------------------

    def from_handle(self, hwnd: int) -> AutomationElement:
        """Return the element for a window handle."""
        return self.automation.automation_base.from_handle(hwnd)

    def focused_pid(self) -> int:
        """Return the process id of the focused element, or 0."""
        try:
            element = self.automation.automation_base.focused_element()
            return _value(element.raw_element.Properties.ProcessId, 0) if element else 0
        except Exception:
            logger.debug("Could not read the focused element", exc_info=True)
            return 0

    def alive(self, element: AutomationElement) -> bool:
        """Return whether the element still exists."""
        try:
            element.raw_element.Properties.ProcessId.Value  # noqa: B018 - raises when the element is gone
            return bool(element.is_available)
        except Exception:
            return False

    def info(self, element: AutomationElement) -> Info:
        """Read basic properties."""
        props = element.raw_element.Properties
        rect = _value(props.BoundingRectangle, None)
        handle = _value(props.NativeWindowHandle, None)
        return Info(
            name=str(_value(props.Name, "")),
            automation_id=str(_value(props.AutomationId, "")),
            control_type=str(_value(props.ControlType, "Custom")),
            class_name=str(_value(props.ClassName, "")),
            pid=int(_value(props.ProcessId, 0)),
            hwnd=int(handle.ToInt64()) if handle is not None else 0,
            enabled=bool(_value(props.IsEnabled, False)),
            offscreen=bool(_value(props.IsOffscreen, False)),
            rect=(rect.Left, rect.Top, rect.Right, rect.Bottom) if rect is not None else (0, 0, 0, 0),
            key=_key(props),
        )

    def parent(self, element: AutomationElement) -> AutomationElement | None:
        """Return the parent element, or None at the top."""
        try:
            return element.parent
        except Exception:
            return None

    # -- tree -----------------------------------------------------------------

    def _cache_request(self) -> CacheRequest:
        automation = self.automation.cs_automation
        library = automation.PropertyLibrary
        request = CacheRequest()
        for prop in (
            library.Element.Name, library.Element.AutomationId, library.Element.ControlType,
            library.Element.IsEnabled, library.Element.IsOffscreen, library.Element.ProcessId,
            library.Element.RuntimeId,
        ):  # fmt: skip
            request.add_property(prop)
        request.tree_scope = TreeScope.Subtree
        # FlaUI defaults to None, which returns elements that cannot be acted on later.
        request.automation_element_mode = AutomationElementMode.Full
        # The control view, as Inspect shows it; the default raw view is much noisier.
        request.tree_filter = CSPropertyCondition(library.Element.IsControlElement, True)
        return request

    def _states(self, element: Any) -> tuple[str, ...]:
        """Read toggle, selection, expand and value state (live, one call each)."""
        states: list[str] = []
        control = str(_value(element.Properties.ControlType, ""))
        try:
            patterns = element.Patterns
            if control in ("CheckBox", "Button", "MenuItem") and (p := patterns.Toggle.PatternOrDefault):
                states.append(_TOGGLE.get(str(_value(p.ToggleState, "")), ""))
            if control in ("RadioButton", "ListItem", "TabItem", "TreeItem", "DataItem"):
                if (p := patterns.SelectionItem.PatternOrDefault) and _value(p.IsSelected, False):
                    states.append("selected")
            if control in ("ComboBox", "TreeItem", "MenuItem") and (p := patterns.ExpandCollapse.PatternOrDefault):
                states.append(_EXPAND.get(str(_value(p.ExpandCollapseState, "")), ""))
            if control in ("Edit", "ComboBox", "Document", "Spinner"):
                if _value(element.Properties.IsPassword, False):
                    states.append("password")
                elif (p := patterns.Value.PatternOrDefault) and (text := str(_value(p.Value, ""))):
                    short = " ".join(text.split())[:60].replace('"', "'")
                    states.append(f'value="{short}"')
            if control == "ComboBox" and not any(s.startswith("value=") for s in states):
                if (p := patterns.Selection.PatternOrDefault) and (chosen := list(_value(p.Selection, []))):
                    states.append(f'value="{_value(chosen[0].Properties.Name, "")}"')
            if control in ("Slider", "ProgressBar", "Spinner") and (p := patterns.RangeValue.PatternOrDefault):
                states.append(f"value={_value(p.Value, 0):g}")
        except Exception:
            logger.debug("Could not read element state", exc_info=True)
        return tuple(s for s in states if s)

    def tree(self, root: AutomationElement, allowed_pid: Any, include_offscreen: bool, depth: int) -> Node:
        """Fetch the control tree under ``root`` in one cached UIA call, then read states.

        :param root: Element to start at.
        :param allowed_pid: Predicate; subtrees of other processes are dropped.
        :param include_offscreen: Also read offscreen subtrees.
        :param depth: Maximum levels below the root.
        """
        request = self._cache_request()
        nodes: list[tuple[Node, Any]] = []

        def walk(raw: Any, level: int) -> Node:
            props = raw.Properties
            node = Node(
                control_type=str(_value(props.ControlType, "Custom")),
                name=str(_value(props.Name, "")),
                automation_id=str(_value(props.AutomationId, "")),
                enabled=bool(_value(props.IsEnabled, True)),
                offscreen=bool(_value(props.IsOffscreen, False)),
                element=AutomationElement(raw_element=raw),
                key=_key(props),
            )
            nodes.append((node, raw))
            if level < depth and len(nodes) < _MAX_TREE_NODES:
                for child in raw.CachedChildren:
                    if not allowed_pid(int(_value(child.Properties.ProcessId, 0))):
                        continue
                    if _value(child.Properties.IsOffscreen, False) and not include_offscreen:
                        continue
                    node.children.append(walk(child, level + 1))
            return node

        with request.activate():
            cached = root.raw_element.FindFirst(TreeScope.Element.value, CSTrueCondition.Default)
            if cached is None:
                raise FlaUIMCPError("The window could not be read. Call list_windows and try again.")
            result = walk(cached, 0)
        # Pattern state is read outside the cache request: only elements that are kept pay for it.
        for node, raw in nodes:
            node.states = self._states(raw)
        return result

    def find(
        self, root: AutomationElement, automation_id: str, name: str, control_type: str, xpath: str
    ) -> list[AutomationElement]:
        """Find descendants matching all given criteria, or one XPath match."""
        if xpath:
            try:
                return [root.find_first_by_x_path(xpath)]
            except Exception as error:
                if type(error).__name__ == "ElementNotFound":
                    return []
                raise FlaUIMCPError(f"XPath search failed: {error}") from error
        cf = self.automation.cf
        conditions = []
        if automation_id:
            conditions.append(cf.by_automation_id(automation_id))
        if name:
            conditions.append(cf.by_name(name))
        if control_type:
            matches = [t for t in ControlType if t.name.lower() == control_type.lower()]
            if not matches:
                raise FlaUIMCPError(f"Unknown control_type '{control_type}'. Use a name such as Button or Edit.")
            conditions.append(cf.by_control_type(matches[0]))
        condition = conditions[0]
        for extra in conditions[1:]:
            condition = condition.and_(extra)
        return list(root.find_all_descendants(condition))

    # -- patterns -------------------------------------------------------------

    def invoke(self, element: AutomationElement) -> None:
        """Invoke an element."""
        if not (pattern := _pattern(element, "Invoke")):
            raise UnsupportedActionError("This element cannot be invoked. Try click, toggle or select.")
        pattern.Invoke()

    def toggle(self, element: AutomationElement) -> str:
        """Toggle an element and return the new state."""
        if not (pattern := _pattern(element, "Toggle")):
            raise UnsupportedActionError("This element cannot be toggled. Try invoke, select or click.")
        pattern.Toggle()
        return _TOGGLE.get(str(_value(pattern.ToggleState, "")), "unknown")

    def select(self, element: AutomationElement, item: str) -> str:
        """Select the element, or its child item named ``item``; return the selected name."""
        target = element
        container = _pattern(element, "ExpandCollapse")
        if item:
            if container:
                container.Expand()
            # Drop-down items appear a moment after expanding.
            deadline = time.monotonic() + (2 if container else 0)
            while not (matches := list(element.find_all_descendants(self.automation.cf.by_name(item)))):
                if time.monotonic() >= deadline:
                    break
                time.sleep(0.05)
            selectable = [m for m in matches if _pattern(m, "SelectionItem")]
            # A match may be the text inside the item; its parent is then the selectable one.
            selectable += [p for m in matches if (p := self.parent(m)) and _pattern(p, "SelectionItem")]
            if not selectable:
                if container:
                    container.Collapse()
                raise UnsupportedActionError(f"No selectable item named '{item}' in this element.")
            target = selectable[0]
        if not (pattern := _pattern(target, "SelectionItem")):
            raise UnsupportedActionError("This element cannot be selected. Pass item to pick a child of a list.")
        pattern.Select()
        if item and container:
            container.Collapse()
        return item or self.info(target).name

    def set_value(self, element: AutomationElement, value: str) -> None:
        """Set a numeric or text value through a UIA pattern."""
        # RangeValue first: for sliders, the Value pattern of the same element may mean a percentage.
        if (pattern := _pattern(element, "RangeValue")) and not _value(pattern.IsReadOnly, True):
            try:
                number = float(value)
            except ValueError:
                raise FlaUIMCPError("This element takes a number.") from None
            low, high = _value(pattern.Minimum, number), _value(pattern.Maximum, number)
            if not low <= number <= high:
                raise FlaUIMCPError(f"Value must be between {low:g} and {high:g}.")
            pattern.SetValue(number)
            return
        if (pattern := _pattern(element, "Value")) and not _value(pattern.IsReadOnly, True):
            pattern.SetValue(value)
            return
        raise UnsupportedActionError("This element has no writable value. Try type_text.")

    def value(self, element: AutomationElement) -> str | None:
        """Return the current value, never of a password field."""
        props = element.raw_element.Properties
        if _value(props.IsPassword, False):
            return None
        if pattern := _pattern(element, "Value"):
            return str(_value(pattern.Value, ""))
        if pattern := _pattern(element, "RangeValue"):
            return f"{_value(pattern.Value, 0):g}"
        return None

    def states(self, element: AutomationElement) -> tuple[str, ...]:
        """Return the state words shown in snapshots."""
        return self._states(element.raw_element)

    def patterns(self, element: AutomationElement) -> list[str]:
        """Return the names of the action patterns the element supports."""
        names = ("Invoke", "Toggle", "SelectionItem", "ExpandCollapse", "Value", "RangeValue", "Scroll", "Window")
        return [name for name in names if _pattern(element, name)]

    def scroll_into_view(self, element: AutomationElement) -> bool:
        """Scroll an item into view through ScrollItem; False if unsupported."""
        if not (pattern := _pattern(element, "ScrollItem")):
            return False
        pattern.ScrollIntoView()
        return True

    def scroll(self, element: AutomationElement, direction: str, amount: int) -> float | None:
        """Scroll by pages through the Scroll pattern.

        :return: The new position in percent, or None if the element cannot scroll that way.
        """
        vertical = direction in ("up", "down")
        if not (pattern := _pattern(element, "Scroll")):
            return None
        if not _value(pattern.VerticallyScrollable if vertical else pattern.HorizontallyScrollable, False):
            return None
        step = CSScrollAmount.LargeIncrement if direction in ("down", "right") else CSScrollAmount.LargeDecrement
        for _ in range(amount):
            pattern.Scroll(*((CSScrollAmount.NoAmount, step) if vertical else (step, CSScrollAmount.NoAmount)))
        Wait.until_input_is_processed()
        return float(_value(pattern.VerticalScrollPercent if vertical else pattern.HorizontalScrollPercent, 0.0))

    # -- real input -----------------------------------------------------------

    def focus(self, element: AutomationElement) -> None:
        """Give the element keyboard focus."""
        element.focus()
        Wait.until_input_is_processed()

    def clickable_point(self, element: AutomationElement) -> tuple[int, int]:
        """Return the screen point a click on the element would use."""
        try:
            point = element.get_clickable_point()
            return int(point.x), int(point.y)
        except Exception:
            left, top, right, bottom = self.info(element).rect
            if right <= left or bottom <= top:
                raise FlaUIMCPError("The element has no clickable point; it may be hidden or offscreen.") from None
            return (left + right) // 2, (top + bottom) // 2

    def click(self, point: tuple[int, int], button: str) -> None:
        """Click a screen point with the real mouse."""
        target = Point(raw_value=point)
        action = {"left": Mouse.left_click, "double": Mouse.left_double_click, "right": Mouse.right_click}[button]
        action(target, post_wait=True)

    def wheel(self, point: tuple[int, int], direction: str, amount: int) -> None:
        """Turn the mouse wheel over a point."""
        Mouse.move_to(new_position=Point(raw_value=point))
        lines = 3 * amount * (1 if direction in ("up", "left") else -1)
        (Mouse.scroll if direction in ("up", "down") else Mouse.horizontal_scroll)(lines, post_wait=True)

    def hover(self, point: tuple[int, int]) -> None:
        """Move the pointer to a point."""
        Mouse.move_to(new_position=Point(raw_value=point), post_wait=True)

    def drag(self, start: tuple[int, int], end: tuple[int, int], still_safe: Callable[[], bool]) -> bool:
        """Drag from one point to another; cancel with Escape if ``still_safe`` fails before release."""
        Mouse.move_to(new_position=Point(raw_value=start), post_wait=True)
        Mouse.down()
        released = False
        try:
            Wait.until_input_is_processed()
            Mouse.move_to(new_position=Point(raw_value=end), post_wait=True)
            if not still_safe():
                self.press(["ESCAPE"])
                return False
            released = True
            return True
        finally:
            Mouse.up(post_wait=True)
            if not released:
                logger.warning("Drag cancelled before the drop")

    def type_text(self, text: str) -> None:
        """Type text with the real keyboard."""
        Keyboard.type(text)
        Wait.until_input_is_processed()

    def press(self, keys: list[str]) -> None:
        """Press a chord of ``VirtualKeyShort`` names."""
        from flaui.core.windows_api import VirtualKeyShort

        codes = [getattr(VirtualKeyShort, key) for key in keys]
        if len(codes) == 1:
            Keyboard.type_key(codes[0])
        else:
            Keyboard.type_simultaneously(codes)
        Wait.until_input_is_processed()
