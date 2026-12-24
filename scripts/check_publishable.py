"""Fail unless the package can be published.

``[tool.uv.sources]`` is left out of wheel metadata, so PyPI would accept a build made while the wrapper
comes from git, and users would then get whatever wrapper version is on PyPI. This check stops that.
"""

import sys
import tomllib
from pathlib import Path

WRAPPER = "flaui-uiautomation-wrapper"


def problems(pyproject: dict) -> list[str]:
    """Return why the project must not be published."""
    found = []
    if WRAPPER in pyproject.get("tool", {}).get("uv", {}).get("sources", {}):
        found.append(f"[tool.uv.sources] still overrides {WRAPPER}; remove it.")
    requirements = [d for d in pyproject["project"]["dependencies"] if d.startswith(WRAPPER)]
    if not any(">=1.0.0" in r.replace(" ", "") for r in requirements):
        found.append(f"Require the released wrapper: '{WRAPPER}>=1.0.0'.")
    return found


def main() -> None:
    """Check this repository's pyproject.toml."""
    path = Path(__file__).resolve().parent.parent / "pyproject.toml"
    found = problems(tomllib.loads(path.read_text(encoding="utf-8")))
    for problem in found:
        print(f"::error::{problem}")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
