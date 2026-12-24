"""In-memory stand-ins for the adapter and Win32 queries."""

from flaui_mcp.adapter_types import Info
from flaui_mcp.safety import AllowList
from flaui_mcp.session import Session
from flaui_mcp.win32 import WindowRecord

APP, OTHER = 100, 200
PATHS = {APP: r"C:\apps\app.exe", OTHER: r"C:\apps\other.exe"}


class Element:
    """A fake element."""

    def __init__(self, pid: int = APP, hwnd: int = 1) -> None:
        """Belong to a process and window."""
        self.pid = pid
        self.hwnd = hwnd
        self.gone = False


class System:
    """Fake Win32 queries; tests move focus by assigning attributes."""

    def __init__(self) -> None:
        """The app is in front."""
        self.foreground = 1
        self.point_pid = APP
        self.can_focus = True

    def process_path(self, pid: int) -> str | None:
        """Look up a fake path."""
        return PATHS.get(pid)

    def top_windows(self) -> list[WindowRecord]:
        """One window per process."""
        return [WindowRecord(1, "App", APP), WindowRecord(2, "Other", OTHER)]

    def foreground_window(self) -> int:
        """Current foreground."""
        return self.foreground

    def window_pid(self, hwnd: int) -> int:
        """Owner of a window."""
        return {1: APP, 2: OTHER}.get(hwnd, 0)

    def pid_at_point(self, x: int, y: int) -> int:
        """Owner of the window under the point."""
        return self.point_pid

    def root_window(self, hwnd: int) -> int:
        """Windows are already roots."""
        return hwnd

    def bring_to_front(self, hwnd: int) -> None:
        """Move the window forward unless Windows refuses."""
        if self.can_focus:
            self.foreground = hwnd


class Backend:
    """Records what would have been done."""

    def __init__(self, system: System) -> None:
        """Start with an empty log."""
        self.system = system
        self.log: list[object] = []
        self.steal_focus_after_typing = False

    def from_handle(self, hwnd: int) -> Element:
        """Element for a window."""
        return Element(self.system.window_pid(hwnd), hwnd)

    def alive(self, element: Element) -> bool:
        """Whether it exists."""
        return not element.gone

    def info(self, element: Element) -> Info:
        """Basic facts."""
        return Info("OK", "ok", "Button", "", element.pid, element.hwnd, True, False, (0, 0, 10, 10))

    def parent(self, element: Element) -> None:
        """No parents."""

    def focused_pid(self) -> int:
        """Focus follows the foreground window."""
        return self.system.window_pid(self.system.foreground)

    def focus(self, element: Element) -> None:
        """Focusing moves nothing when Windows refuses."""

    def clickable_point(self, element: Element) -> tuple[int, int]:
        """Middle of the element."""
        return 5, 5

    def click(self, point: tuple[int, int], button: str) -> None:
        """Record a click."""
        self.log.append(("click", button))

    def type_text(self, text: str) -> None:
        """Record typing."""
        self.log.append(text)
        if self.steal_focus_after_typing:
            self.system.foreground = 2

    def press(self, keys: list[str]) -> None:
        """Record a chord."""
        self.log.append(keys)

    def invoke(self, element: Element) -> None:
        """Record an invoke."""
        self.log.append("invoke")

    def close(self, app: object, force: bool) -> bool:
        """Record closing."""
        self.log.append(("close", force))
        return True

    def attach(self, pid: int) -> object:
        """Any object will do."""
        return object()


def make_session(allowed: tuple[str, ...] = ("app.exe",)) -> tuple[Session, Backend, System]:
    """Build a session over fakes."""
    system = System()
    backend = Backend(system)
    return Session(backend, AllowList(allowed), system), backend, system
