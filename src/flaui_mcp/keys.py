"""Parsing of key chords such as ``ctrl+shift+s``."""

from flaui_mcp.errors import FlaUIMCPError, NotAllowedError

MODIFIERS = {"ctrl": "CONTROL", "control": "CONTROL", "shift": "SHIFT", "alt": "ALT"}

NAMED = {
    "enter": "ENTER", "return": "ENTER", "tab": "TAB", "esc": "ESCAPE", "escape": "ESCAPE", "space": "SPACE",
    "backspace": "BACK", "delete": "DELETE", "del": "DELETE", "insert": "INSERT", "home": "HOME", "end": "END",
    "pageup": "PRIOR", "pagedown": "NEXT", "up": "UP", "down": "DOWN", "left": "LEFT", "right": "RIGHT",
}  # fmt: skip

_WINDOWS_KEYS = {"win", "windows", "meta", "cmd", "super", "lwin", "rwin"}
_ESCAPES = [{"ALT", "TAB"}, {"ALT", "ESCAPE"}, {"CONTROL", "ESCAPE"}, {"CONTROL", "ALT", "DELETE"}]


def parse_chord(chord: str) -> list[str]:
    """Parse one chord into virtual key names, modifiers first.

    :param chord: Keys joined by ``+``.
    :return: ``VirtualKeyShort`` member names.
    :raises NotAllowedError: If the chord would leave the target application.
    :raises FlaUIMCPError: If a key is unknown.
    """
    parts = [part.strip().lower() for part in chord.split("+")]
    if _WINDOWS_KEYS & set(parts):
        raise NotAllowedError("Refused: the Windows key reaches outside the allowed application.")
    keys: list[str] = []
    for position, part in enumerate(parts):
        last = position == len(parts) - 1
        if part in MODIFIERS:
            keys.append(MODIFIERS[part])
        elif last and part in NAMED:
            keys.append(NAMED[part])
        elif last and len(part) == 1 and part.isascii() and part.isalnum():
            keys.append(f"KEY_{part.upper()}")
        elif last and part[:1] == "f" and part[1:].isdigit() and 1 <= int(part[1:]) <= 24:
            keys.append(part.upper())
        else:
            raise FlaUIMCPError(f"Unknown key '{part}' in '{chord}'. Use forms like 'ctrl+s', 'enter', 'alt+f4'.")
    if any(blocked <= set(keys) for blocked in _ESCAPES):
        raise NotAllowedError(f"Refused: '{chord}' switches away from the allowed application.")
    return keys
