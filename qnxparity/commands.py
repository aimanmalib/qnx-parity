"""Handlers for ``compare``, ``explain`` and ``check``. Each returns an exit code."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from qnxparity import exceptions, report
from qnxparity.compare import RunError, compare, load_run
from qnxparity.config import defaults, exit_code
from qnxparity.model import ParseError

DRAFT_HEADER = (
    "# Exceptions for qnx-parity: one entry per test that fails (or is missing) only on QNX.\n"
    "# Fill in class and reason for each drafted entry; an empty one keeps the comparison failing.\n"
)


HANDLED = ("compare", "explain", "check")
LOAD_ERRORS = (RunError, ParseError, exceptions.ExceptionsError)


class UsageError(ValueError):
    """The paths given on the command line do not name both runs."""


def add_arguments(name: str, sub: argparse.ArgumentParser) -> None:
    """Options shared by the three commands, plus each command's own."""
    if name == "check":
        sub.add_argument("folder", nargs="*", help="one or more folders holding linux/, qnx/ and exceptions.toml")
    else:
        sub.add_argument("folder", nargs="?", help="folder holding linux/, qnx/ and exceptions.toml")
    sub.add_argument("--linux", metavar="DIR", help="Linux reference run folder (default: <folder>/linux)")
    sub.add_argument("--qnx", metavar="DIR", help="QNX run folder (default: <folder>/qnx)")
    sub.add_argument("--exceptions", metavar="FILE", help="exceptions file (default: <folder>/exceptions.toml)")
    sub.add_argument("--strict", action="store_true", help="also fail when an exception explains nothing")
    if name in ("compare", "check"):
        sub.add_argument("--format", choices=defaults()["report"]["formats"], help="report format")
        sub.add_argument("--output", metavar="FILE", help="write the report to FILE instead of standard output")
    if name == "explain":
        sub.add_argument("--draft", action="store_true",
                         help="append an empty entry to the exceptions file for each unexplained difference")


def paths(args: argparse.Namespace) -> tuple[Path, Path, Path]:
    """Run folders and exceptions file. Without a folder, the exceptions file defaults to the current one."""
    cfg, folder = defaults(), Path(args.folder) if args.folder else Path(".")
    if not args.folder and not (args.linux and args.qnx):
        raise UsageError("give a folder, or both --linux and --qnx")
    linux = Path(args.linux) if args.linux else folder / cfg["run"]["linux"]
    qnx = Path(args.qnx) if args.qnx else folder / cfg["run"]["qnx"]
    exc = Path(args.exceptions) if args.exceptions else folder / cfg["exceptions"]["file"]
    return linux, qnx, exc


def summary(data: dict) -> str:
    counts = ", ".join(f"{c} {n}" for c, n in data["counts"].items() if n)
    lines = [f"{data['recipe'] or 'parity'}: {counts}"]
    by_id = {t["id"]: t for t in data["tests"]}
    for tid in data["unexplained"]:
        t = by_id[tid]
        lines.append(f"  no reason: {tid} ({t['class']}, linux={t['linux'] or 'missing'}, qnx={t['qnx'] or 'missing'})")
    for e in data["incomplete"]:
        lines.append(f"  incomplete: line {e['line']}: {e['match']}: {e['problem']}")
    for e in data["stale"]:
        lines.append(f"  stale: line {e['line']}: {e['match']} explains no difference")
    lines.append(f"result: {report.verdict_text(data)} (exit {data['exit']})")
    return "\n".join(lines) + "\n"


def write(text: str, output: str | None) -> None:
    if output:
        Path(output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def evaluate(linux_dir: Path, qnx_dir: Path, exc_path: Path, strict: bool) -> dict:
    """Load both runs and the exceptions file and return the report data. Raises LOAD_ERRORS."""
    linux, qnx = load_run(linux_dir), load_run(qnx_dir)
    rows = compare(linux, qnx)
    verdict = exceptions.evaluate(rows, exceptions.load(exc_path))
    return report.to_dict(report.header(linux, qnx), rows, verdict, strict)


def run(name: str, args: argparse.Namespace) -> int:
    try:
        linux_dir, qnx_dir, exc_path = paths(args)
        if name == "explain" and args.draft:
            linux, qnx = load_run(linux_dir), load_run(qnx_dir)
            rows = compare(linux, qnx)
            entries = exceptions.load(exc_path)
            _draft(exc_path, exceptions.evaluate(rows, entries), entries)
        data = evaluate(linux_dir, qnx_dir, exc_path, args.strict)
    except UsageError as exc:
        print(f"qnx-parity {name}: {exc}", file=sys.stderr)
        return exit_code("usage")
    except LOAD_ERRORS as exc:
        print(f"qnx-parity {name}: {exc}", file=sys.stderr)
        return exit_code("error")
    fmt = getattr(args, "format", None)
    if fmt:
        write(report.RENDER[fmt](data), args.output)
    elif name == "compare":
        write(report.to_markdown(data), args.output)
    else:
        write(summary(data), getattr(args, "output", None))
    if name == "compare" and (fmt or args.output):
        sys.stderr.write(f"result: {report.verdict_text(data)} (exit {data['exit']})\n")
    return data["exit"]


def _draft(path: Path, verdict: exceptions.Verdict, entries: list[exceptions.Entry]) -> None:
    """Append one empty entry per unexplained row that no existing (incomplete) entry covers yet."""
    todo = [r for r in verdict.unexplained if not any(e.matches(r.id) for e in entries)]
    if not todo:
        print(f"explain: nothing new to draft in {path}", file=sys.stderr)
        return
    old = path.read_text(encoding="utf-8") if path.exists() else DRAFT_HEADER
    if old and not old.endswith("\n"):
        old += "\n"
    path.write_text(old + exceptions.draft(todo), encoding="utf-8")
    print(f"explain: drafted {len(todo)} entr{'y' if len(todo) == 1 else 'ies'} in {path};"
          " fill in class and reason", file=sys.stderr)
