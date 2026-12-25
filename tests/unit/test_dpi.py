"""The server must use physical pixels on every monitor, whatever the library sets when it loads."""

import subprocess
import sys

_PROBE = """
import ctypes
from flaui_mcp.safety import AllowList
from flaui_mcp.server import create_session
create_session("uia3", AllowList([]))
user32 = ctypes.windll.user32
user32.GetThreadDpiAwarenessContext.restype = ctypes.c_void_p
user32.AreDpiAwarenessContextsEqual.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
print(user32.AreDpiAwarenessContextsEqual(user32.GetThreadDpiAwarenessContext(), -4))
"""


def test_real_session_is_per_monitor_dpi_aware() -> None:
    """A fresh process, because awareness can be set only once per process."""
    result = subprocess.run([sys.executable, "-c", _PROBE], capture_output=True, text=True, check=True, timeout=60)
    assert result.stdout.strip() == "1"
