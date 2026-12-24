"""Plain data returned by the adapter; no .NET imports."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Info:
    """Basic facts about an element."""

    name: str
    automation_id: str
    control_type: str
    class_name: str
    pid: int
    hwnd: int
    enabled: bool
    offscreen: bool
    rect: tuple[int, int, int, int]
    key: tuple[int, ...] = ()
