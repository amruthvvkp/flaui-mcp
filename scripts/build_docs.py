"""Build the documentation the way CI does, or serve it with ``--serve``."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    """Generate the build-time pages, then build strictly or serve."""
    parser = argparse.ArgumentParser(description="Build the documentation.")
    parser.add_argument("--base-url", default="https://mcp.pyflaui.dev/latest/", help="where llms.txt links point")
    parser.add_argument("--serve", action="store_true", help="serve the site locally instead of building it")
    args = parser.parse_args()
    zensical = ["zensical", "serve"] if args.serve else ["zensical", "build", "--strict"]
    for command in (
        [sys.executable, "scripts/build_tools_page.py"],
        [sys.executable, "scripts/build_changelog.py"],
        [sys.executable, "scripts/build_llms_txt.py", "--base-url", args.base_url],
        [*zensical, "-f", "zensical.toml"],
    ):
        code = subprocess.run(command, cwd=ROOT, check=False).returncode
        if code:
            sys.exit(code)


if __name__ == "__main__":
    main()
