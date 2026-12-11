"""``qnx-parity import``: record result files that another harness produced as a run folder.

A port that already has its own test scripts can use the comparison without rewriting them. The run
folder written here has the same layout as one written by ``run`` (results/, fingerprint.txt,
run.json), with durations removed the same way and ``"imported": true`` in run.json.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from qnxparity import __version__, normalise
from qnxparity.config import defaults, exit_code
from qnxparity.model import ParseError
from qnxparity.parse import PARSERS, parse_file


class ImportRejected(ValueError):
    """The files given cannot be recorded as a run (bad fingerprint, wrong format, folder exists)."""


def add_arguments(sub: argparse.ArgumentParser) -> None:
    sub.add_argument("folder", help="example folder; the run is written to <folder>/linux or <folder>/qnx")
    sub.add_argument("files", nargs="+", metavar="RESULT", help="result files produced by the other harness")
    sub.add_argument("--side", required=True, choices=sorted(defaults()["import"]["kind"]),
                     help="which side of the comparison these results are")
    sub.add_argument("--format", required=True, choices=sorted(PARSERS), help="format of the result files")
    sub.add_argument("--fingerprint", required=True, metavar="FILE",
                     help="text describing the machine that ran the suite; must include its `uname -a` line")
    sub.add_argument("--recipe", metavar="NAME", help="recipe name recorded in run.json (default: folder name)")
    sub.add_argument("--rev", metavar="REV", default="", help="upstream revision the suite was run at")
    sub.add_argument("--source", metavar="TEXT", default="",
                     help="where the results come from, recorded in run.json (e.g. the port's own target run)")
    sub.add_argument("--strip", metavar="PREFIX", action="append", default=[],
                     help="absolute path prefix to remove from the result files (repeatable)")
    sub.add_argument("--force", action="store_true", help="replace an existing run folder")


def fingerprint(text: str, side: str) -> str:
    """The fingerprint with its uname line first and the machine name replaced by the placeholder."""
    cfg = defaults()
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    prefixes = tuple(cfg["import"]["uname_prefixes"])
    at = next((i for i, ln in enumerate(lines) if ln.startswith(prefixes)), None)
    if at is None:
        raise ImportRejected(f"the fingerprint has no `uname -a` line (one starting with {', '.join(map(repr, prefixes))})")
    words = lines.pop(at).split()
    if len(words) < 3:
        raise ImportRejected("the fingerprint's uname line is too short to be `uname -a` output")
    words[1] = cfg["target"]["hostname"][cfg["import"]["kind"][side]]
    return "\n".join([" ".join(words), *lines]) + "\n"


def _clean(text: str, strip: list[str]) -> str:
    for prefix in strip:
        text = text.replace(prefix.rstrip("/") + "/", "")
    return normalise.scrub(text)


def stage_run(args: argparse.Namespace, stage: Path) -> dict:
    """Fill ``stage`` with the run folder. Raises ImportRejected."""
    cfg = defaults()
    fp_text = Path(args.fingerprint).read_text(encoding="utf-8", errors="replace")
    fp = fingerprint(fp_text, args.side)
    results = stage / cfg["run"]["results_dir"]
    results.mkdir(parents=True)
    names: list[str] = []
    for src in map(Path, args.files):
        if src.name in names:
            raise ImportRejected(f"two result files are both called {src.name}")
        dest = results / src.name
        dest.write_text(_clean(src.read_text(encoding="utf-8", errors="replace"), args.strip), encoding="utf-8")
        try:
            found = parse_file(dest, args.format)
        except ParseError as exc:
            where = f"{dest}:{exc.line}" if exc.line else str(dest)
            at = f" (line {exc.line})" if exc.line else ""
            raise ImportRejected(f"{src} read as {args.format}{at}: {str(exc)[len(where) + 2:]}") from None
        if not found:
            raise ImportRejected(f"{src}: no test results found when read as {args.format}")
        names.append(src.name)
    meta = {"recipe": args.recipe or Path(args.folder).resolve().name, "rev": args.rev or "unknown",
            "format": args.format, "target": cfg["import"]["kind"][args.side], "imported": True,
            "source": args.source, "files": names, "tool": __version__}
    (stage / cfg["run"]["fingerprint"]).write_text(fp, encoding="utf-8")
    (stage / cfg["run"]["meta"]).write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def run(args: argparse.Namespace) -> int:
    folder = Path(args.folder) / defaults()["run"][args.side]
    missing = [f for f in [args.fingerprint, *args.files] if not Path(f).is_file()]
    if missing:
        print(f"qnx-parity import: not a file: {', '.join(missing)}", file=sys.stderr)
        return exit_code("usage")
    if folder.exists() and not args.force:
        print(f"qnx-parity import: {folder} already exists; use --force to replace it", file=sys.stderr)
        return exit_code("usage")
    folder.parent.mkdir(parents=True, exist_ok=True)
    stage = folder.with_name(f".{folder.name}.partial")
    shutil.rmtree(stage, ignore_errors=True)
    try:
        meta = stage_run(args, stage)
    except ImportRejected as exc:
        shutil.rmtree(stage, ignore_errors=True)
        print(f"qnx-parity import: {exc}", file=sys.stderr)
        return exit_code("error")
    shutil.rmtree(folder, ignore_errors=True)
    stage.rename(folder)
    print(f"{meta['recipe']}: {len(meta['files'])} result file(s) imported into {folder}")
    return exit_code("ok")
