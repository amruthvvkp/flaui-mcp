"""Command line entry point."""

import argparse
import logging
import os
import sys

from flaui_mcp import __version__
from flaui_mcp.safety import AllowList
from flaui_mcp.server import Worker, build_server, create_session

ALLOW_ENV = "FLAUI_MCP_ALLOW_PROCESS"


def parse_args(argv: list[str] | None = None) -> tuple[argparse.Namespace, AllowList]:
    """Parse and validate the command line.

    :param argv: Arguments without the program name; ``sys.argv`` when None.
    """
    parser = argparse.ArgumentParser(prog="flaui-mcp", description="MCP server for Windows desktop apps (stdio).")
    parser.add_argument("--version", action="version", version=f"flaui-mcp {__version__}")
    parser.add_argument(
        "--allow-process",
        action="append",
        default=[],
        metavar="EXE",
        help=f"Executable name or absolute path that may be launched and controlled. Repeatable; {ALLOW_ENV} adds "
        "more, separated by semicolons. Nothing by default.",
    )
    parser.add_argument("--backend", choices=("uia3", "uia2"), default="uia3")
    parser.add_argument("--profile", choices=("control",), default="control")
    parser.add_argument("--no-changes", action="store_true", help="Do not report what changed after actions.")
    parser.add_argument("--confirm-close", action="store_true", help="Ask the user before close_app.")
    parser.add_argument("--log-level", choices=("DEBUG", "INFO", "WARNING", "ERROR"), default="WARNING")
    args = parser.parse_args(argv)
    try:
        allow = AllowList(args.allow_process + [e for e in os.environ.get(ALLOW_ENV, "").split(";") if e.strip()])
    except ValueError as error:
        parser.error(str(error))
    return args, allow


def main() -> None:
    """Run the server over stdio."""
    args, allow = parse_args()
    logging.basicConfig(stream=sys.stderr, level=args.log_level, format="%(levelname)s %(name)s: %(message)s")
    if not allow:
        logging.warning("No --allow-process given: every application action will be refused.")
    worker = Worker(lambda: create_session(args.backend, allow, not args.no_changes))
    server = build_server(worker, confirm_close=args.confirm_close)
    server.run("stdio")


if __name__ == "__main__":
    main()
