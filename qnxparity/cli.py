"""Command-line entry point: ``qnx-parity <command>``."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from qnxparity import __version__, check, commands, importer, runner
from qnxparity.config import exit_code

COMMANDS = {
    "run": "build and run a recipe's test suite on a target (QNX over SSH, or local Linux)",
    "compare": "compare the QNX run with the Linux reference run, test by test",
    "explain": "write or update the exceptions file that explains each QNX-only failure",
    "import": "record result files produced by another test harness as a run folder (durations removed)",
    "check": "verify committed results against the exceptions file (no target needed; for CI)",
}


class _Parser(argparse.ArgumentParser):
    """ArgumentParser whose usage errors use the configured usage exit code."""

    def error(self, message: str) -> None:  # type: ignore[override]
        self.print_usage(sys.stderr)
        self.exit(exit_code("usage"), f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="qnx-parity",
        description="Upstream test-suite parity between a QNX 8.0 target and a Linux reference.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="<command>", parser_class=_Parser)
    sub.required = True
    for name, help_text in COMMANDS.items():
        cmd = sub.add_parser(name, help=help_text, description=help_text)
        if name == "run":
            runner.add_arguments(cmd)
        elif name == "import":
            importer.add_arguments(cmd)
        elif name in commands.HANDLED:
            commands.add_arguments(name, cmd)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "run":
        return runner.main(args)
    if args.command == "import":
        return importer.run(args)
    if args.command == "check":
        return check.run(args)
    return commands.run(args.command, args)


if __name__ == "__main__":
    sys.exit(main())
