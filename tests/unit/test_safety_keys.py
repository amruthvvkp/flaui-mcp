"""Allow-list, launch resolution and key chords."""

from pathlib import Path

import pytest

from flaui_mcp.__main__ import parse_args
from flaui_mcp.errors import FlaUIMCPError, NotAllowedError
from flaui_mcp.keys import parse_chord
from flaui_mcp.safety import AllowList


def test_deny_by_default() -> None:
    """With no list, nothing is allowed and the message says how to allow."""
    allow = AllowList([])
    assert not allow.allows(r"C:\Windows\notepad.exe")
    with pytest.raises(NotAllowedError, match="--allow-process"):
        allow.require(r"C:\Windows\notepad.exe")


def test_names_and_paths() -> None:
    """Names match any folder; full paths only themselves."""
    by_name = AllowList(["Notepad"])
    assert by_name.allows(r"C:\Windows\NOTEPAD.EXE") and not by_name.allows(r"C:\Windows\calc.exe")
    by_path = AllowList([r"C:\Apps\tool.exe"])
    assert by_path.allows(r"c:/apps/TOOL.exe") and not by_path.allows(r"C:\Other\tool.exe")
    assert not by_name.allows(None)


@pytest.mark.parametrize("entry", ["cmd", "PowerShell.exe", r"C:\Python\python.exe", "*.exe", r"sub\a.exe", " "])
def test_dangerous_entries_rejected(entry: str) -> None:
    """Shells, wildcards and relative paths cannot be allowed."""
    with pytest.raises(ValueError):
        AllowList([entry])
    with pytest.raises(SystemExit):
        parse_args(["--allow-process", entry])


def test_resolve_launch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Bare names resolve from absolute PATH folders, never the working directory."""
    exe = tmp_path / "app.exe"
    exe.write_bytes(b"")
    allow = AllowList(["app.exe"])
    assert allow.resolve_launch("app", str(tmp_path)) == str(exe)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(NotAllowedError):
        allow.resolve_launch("app", ".")
    with pytest.raises(NotAllowedError, match="relative"):
        allow.resolve_launch(r".\app.exe")
    with pytest.raises(NotAllowedError, match="not on the allow-list"):
        allow.resolve_launch(r"C:\Windows\System32\cmd.exe")


def test_chords() -> None:
    """Chords map to virtual key names."""
    assert parse_chord("Ctrl+Shift+s") == ["CONTROL", "SHIFT", "KEY_S"]
    assert parse_chord("alt+f4") == ["ALT", "F4"]
    assert parse_chord("enter") == ["ENTER"]


@pytest.mark.parametrize("chord", ["win+r", "alt+tab", "ctrl+esc", "ctrl+shift+esc", "alt+shift+tab"])
def test_chords_that_leave_the_app(chord: str) -> None:
    """System shortcuts are refused."""
    with pytest.raises(NotAllowedError):
        parse_chord(chord)


def test_unknown_key() -> None:
    """Unknown keys show the accepted form."""
    with pytest.raises(FlaUIMCPError, match="ctrl\\+s"):
        parse_chord("ctrl+nope")
