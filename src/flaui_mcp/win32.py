"""Small Win32 queries used for safety checks and window-only capture."""

import ctypes
import io
from ctypes import wintypes
from dataclasses import dataclass

from PIL import Image

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

_H = wintypes.HANDLE
_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.WindowFromPoint.argtypes = [wintypes.POINT]
_user32.WindowFromPoint.restype = wintypes.HWND
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
_user32.GetAncestor.restype = wintypes.HWND
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]
_user32.IsIconic.argtypes = [wintypes.HWND]
_user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
_user32.GetWindowDC.argtypes = [wintypes.HWND]
_user32.GetWindowDC.restype = wintypes.HDC
_user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_kernel32.OpenProcess.restype = _H
_kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_kernel32.QueryFullProcessImageNameW.argtypes = [_H, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
_kernel32.CloseHandle.argtypes = [_H]
_gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
_gdi32.CreateCompatibleDC.restype = wintypes.HDC
_gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
_gdi32.CreateCompatibleBitmap.restype = _H
_gdi32.SelectObject.argtypes = [wintypes.HDC, _H]
_gdi32.SelectObject.restype = _H
_gdi32.DeleteObject.argtypes = [_H]
_gdi32.DeleteDC.argtypes = [wintypes.HDC]
_gdi32.GetDIBits.argtypes = [
    wintypes.HDC, _H, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT
]  # fmt: skip


@dataclass(frozen=True)
class WindowRecord:
    """A visible top-level window."""

    hwnd: int
    title: str
    pid: int


def set_dpi_aware() -> None:
    """Use physical pixels everywhere so points and rectangles agree."""
    _user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))


def process_path(pid: int) -> str | None:
    """Return the executable path of a process, or None if it cannot be read."""
    handle = _kernel32.OpenProcess(0x1000, False, pid)
    if not handle:
        return None
    try:
        buffer = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(buffer))
        if not _kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return None
        return buffer.value
    finally:
        _kernel32.CloseHandle(handle)


def window_pid(hwnd: int | None) -> int:
    """Return the process id owning a window, or 0."""
    pid = wintypes.DWORD(0)
    if hwnd:
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def foreground_window() -> int:
    """Return the foreground window handle, or 0."""
    return _user32.GetForegroundWindow() or 0


def pid_at_point(x: int, y: int) -> int:
    """Return the process id of the window that would receive a click at this point."""
    return window_pid(_user32.WindowFromPoint(wintypes.POINT(x, y)))


def root_window(hwnd: int) -> int:
    """Return the top-level window containing a window."""
    return (_user32.GetAncestor(hwnd, 2) or hwnd) if hwnd else 0


def bring_to_front(hwnd: int) -> None:
    """Restore a window if minimised and ask Windows to make it foreground."""
    root = root_window(hwnd)
    if _user32.IsIconic(root):
        _user32.ShowWindow(root, 9)
    _user32.SetForegroundWindow(root)


def top_windows() -> list[WindowRecord]:
    """Return visible top-level windows with a non-empty size."""
    found: list[WindowRecord] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd: int, _: int) -> bool:
        rect = wintypes.RECT()
        if _user32.IsWindowVisible(hwnd) and _user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            if rect.right > rect.left and rect.bottom > rect.top:
                title = ctypes.create_unicode_buffer(256)
                _user32.GetWindowTextW(hwnd, title, len(title))
                found.append(WindowRecord(int(hwnd), title.value, window_pid(hwnd)))
        return True

    _user32.EnumWindows(visit, 0)
    return found


class _BitmapInfoHeader(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD),
    ]  # fmt: skip


def capture_window(hwnd: int, crop: tuple[int, int, int, int] | None = None, max_width: int = 1600) -> bytes:
    """Render one window to PNG, without whatever overlaps it on screen.

    :param hwnd: Window to render.
    :param crop: Screen rectangle (left, top, right, bottom) to cut out.
    :param max_width: Downscale wider images.
    :return: PNG bytes.
    :raises OSError: If Windows cannot render the window.
    """
    rect = wintypes.RECT()
    if not _user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise OSError("The window no longer exists.")
    width, height = rect.right - rect.left, rect.bottom - rect.top
    window_dc = _user32.GetWindowDC(hwnd)
    memory_dc = _gdi32.CreateCompatibleDC(window_dc)
    bitmap = _gdi32.CreateCompatibleBitmap(window_dc, width, height)
    try:
        previous = _gdi32.SelectObject(memory_dc, bitmap)
        rendered = _user32.PrintWindow(hwnd, memory_dc, 2)
        _gdi32.SelectObject(memory_dc, previous)
        header = _BitmapInfoHeader(ctypes.sizeof(_BitmapInfoHeader), width, -height, 1, 32)
        pixels = ctypes.create_string_buffer(width * height * 4)
        copied = _gdi32.GetDIBits(memory_dc, bitmap, 0, height, pixels, ctypes.byref(header), 0)
        if not rendered or not copied:
            raise OSError("Windows could not render the window.")
    finally:
        _gdi32.DeleteObject(bitmap)
        _gdi32.DeleteDC(memory_dc)
        _user32.ReleaseDC(hwnd, window_dc)
    image = Image.frombuffer("RGB", (width, height), pixels.raw, "raw", "BGRX", 0, 1)
    if crop:
        box = (crop[0] - rect.left, crop[1] - rect.top, crop[2] - rect.left, crop[3] - rect.top)
        box = (max(box[0], 0), max(box[1], 0), min(box[2], width), min(box[3], height))
        if box[2] <= box[0] or box[3] <= box[1]:
            raise OSError("The element is outside its window.")
        image = image.crop(box)
    if image.width > max_width:
        image = image.resize((max_width, round(image.height * max_width / image.width)))
    output = io.BytesIO()
    image.save(output, "PNG")
    return output.getvalue()
