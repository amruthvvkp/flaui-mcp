"""Process allow-list and launch resolution. Everything is denied unless listed."""

import ntpath
import os
from collections.abc import Iterable

from flaui_mcp.errors import NotAllowedError

#: Programs that run arbitrary commands. They can never be allow-listed.
BLOCKED = frozenset(
    f"{name}.exe"
    for name in (
        "bash cmd conhost cscript explorer msbuild mshta node openconsole perl powershell powershell_ise pwsh py "
        "python pythonw regsvr32 ruby rundll32 sh taskmgr windowsterminal wsl wscript wt"
    ).split()
)


def _with_exe(name: str) -> str:
    name = name.lower()
    return name if name.endswith(".exe") else f"{name}.exe"


class AllowList:
    """Executables the server may launch, read and control."""

    def __init__(self, entries: Iterable[str]) -> None:
        """Parse ``--allow-process`` values.

        :param entries: Executable names (``notepad.exe``) or absolute paths.
        :raises ValueError: If an entry is relative, a wildcard or a blocked program.
        """
        self.names: set[str] = set()
        self.paths: set[str] = set()
        for raw in entries:
            entry = raw.strip()
            base = _with_exe(ntpath.basename(entry))
            if not entry or "*" in entry or "?" in entry:
                raise ValueError(f"Invalid --allow-process value {raw!r}: give an executable name or absolute path.")
            if base in BLOCKED:
                raise ValueError(f"{base} runs arbitrary commands and cannot be allowed.")
            if ntpath.isabs(entry):
                self.paths.add(ntpath.normcase(ntpath.normpath(entry)))
            elif ntpath.basename(entry) == entry:
                self.names.add(base)
            else:
                raise ValueError(f"Invalid --allow-process value {raw!r}: relative paths are not accepted.")

    def __bool__(self) -> bool:
        """Return whether anything is allowed."""
        return bool(self.names or self.paths)

    def describe(self) -> str:
        """Return the entries for error messages."""
        return ", ".join(sorted(self.names | self.paths)) or "none"

    def allows(self, path: str | None) -> bool:
        """Return whether a process with this executable path is allowed.

        :param path: Full image path, or None when it could not be read.
        """
        if not path:
            return False
        base = ntpath.basename(path).lower()
        if base in BLOCKED:
            return False
        return base in self.names or ntpath.normcase(ntpath.normpath(path)) in self.paths

    def require(self, path: str | None) -> None:
        """Raise unless the path is allowed.

        :param path: Full image path of the target process.
        :raises NotAllowedError: If it is not allowed.
        """
        if not self.allows(path):
            name = ntpath.basename(path) if path else "an unreadable (elevated or exited) process"
            hint = "" if self else " Start the server with --allow-process <exe>."
            raise NotAllowedError(f"Refused: {name} is not on the allow-list (allowed: {self.describe()}).{hint}")

    def resolve_launch(self, executable: str, search_path: str | None = None) -> str:
        """Turn a launch request into an allowed absolute path.

        Bare names are looked up in absolute PATH folders only, never in the working directory.

        :param executable: Absolute path or bare executable name.
        :param search_path: PATH value to search; the process PATH when None.
        :return: Absolute path of the executable.
        :raises NotAllowedError: If it is not found or not allowed.
        """
        if os.path.isabs(executable):
            candidates = [executable]
        elif ntpath.basename(executable) != executable:
            raise NotAllowedError("Refused: give an absolute path or a bare executable name, not a relative path.")
        else:
            name = _with_exe(executable)
            candidates = [path for path in sorted(self.paths) if ntpath.basename(path).lower() == name]
            folders = (os.environ.get("PATH", "") if search_path is None else search_path).split(os.pathsep)
            candidates += [os.path.join(folder, name) for folder in folders if os.path.isabs(folder)]
        for candidate in candidates:
            if os.path.isfile(candidate):
                full = os.path.abspath(candidate)
                self.require(full)
                if not full.lower().endswith(".exe"):
                    raise NotAllowedError("Refused: only .exe files can be launched.")
                return full
        self.require(executable)
        raise NotAllowedError(f"Executable not found: {executable}")
