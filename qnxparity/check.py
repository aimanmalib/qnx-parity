"""``check``: the CI gate. Verifies one or more committed example folders without any target."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from qnxparity import commands, report
from qnxparity.config import defaults, exit_code


class CheckError(ValueError):
    """A committed folder is not usable as evidence (for example, it names no target)."""


def _require_fingerprints(data: dict) -> None:
    if not defaults()["check"]["require_fingerprint"]:
        return
    name = defaults()["run"]["fingerprint"]
    for side in ("linux", "qnx"):
        if not data[side]["fingerprint"]:
            raise CheckError(f"{data[side]['path']}: no {name}; results cannot be traced to a target")


def check_one(linux: Path, qnx: Path, exc: Path, strict: bool) -> dict:
    """Report data for one folder, or ``{"error": message, "exit": <error code>}``."""
    try:
        data = commands.evaluate(linux, qnx, exc, strict)
        _require_fingerprints(data)
        return data
    except (*commands.LOAD_ERRORS, CheckError) as err:
        return {"error": str(err), "exit": exit_code("error")}


def combined_exit(codes: list[int]) -> int:
    for name in defaults()["check"]["exit_order"]:
        if exit_code(name) in codes:
            return exit_code(name)
    return max(codes)


def _targets(args: argparse.Namespace) -> list[tuple[str, Path, Path, Path]]:
    folders = list(args.folder or [])
    if len(folders) > 1 and (args.linux or args.qnx or args.exceptions):
        raise commands.UsageError("--linux, --qnx and --exceptions apply to a single folder")
    if len(folders) <= 1:
        args.folder = folders[0] if folders else None
        label = folders[0] if folders else "parity"
        return [(label, *commands.paths(args))]
    cfg = defaults()
    return [(f, Path(f) / cfg["run"]["linux"], Path(f) / cfg["run"]["qnx"], Path(f) / cfg["exceptions"]["file"])
            for f in folders]


def _label(folder: str) -> str:
    return Path(folder).name or folder


def render(results: list[tuple[str, dict]], fmt: str | None) -> str:
    single = len(results) == 1
    if fmt == "junit":
        suites = [report.error_suite(_label(f), d["error"]) if "error" in d else report.junit_suite(d)
                  for f, d in results]
        if single and "error" not in results[0][1]:
            return report.to_junit(results[0][1])
        return report.to_junit_many(suites)
    if fmt == "html":  # one page for every folder that loaded; load errors are on standard error
        from qnxparity import htmlreport
        return htmlreport.render([(d, {}) for _, d in results if "error" not in d])
    if fmt == "json":
        if single:
            return report.to_json(results[0][1])
        rc = combined_exit([d["exit"] for _, d in results])
        return json.dumps({"exit": rc, "folders": [{"folder": f, **d} for f, d in results]},
                          indent=2, ensure_ascii=False) + "\n"
    parts = []
    for folder, d in results:
        if "error" in d:
            parts.append(f"{_label(folder)}: error: {d['error']}\n")
        else:
            parts.append(report.to_markdown(d) if fmt == "md" else commands.summary(d))
    if not single:
        rc = combined_exit([d["exit"] for _, d in results])
        bad = sum(1 for _, d in results if d["exit"] != exit_code("ok"))
        parts.append(f"checked {len(results)} folders, {bad} not clean (exit {rc})\n")
    return "\n".join(parts) if fmt == "md" else "".join(parts)


def run(args: argparse.Namespace) -> int:
    try:
        targets = _targets(args)
    except commands.UsageError as err:
        print(f"qnx-parity check: {err}", file=sys.stderr)
        return exit_code("usage")
    results = [(label, check_one(linux, qnx, exc, args.strict)) for label, linux, qnx, exc in targets]
    for folder, d in results:
        if "error" in d:
            print(f"qnx-parity check: {d['error']}", file=sys.stderr)
    commands.write(render(results, args.format), args.output)
    if args.output:
        sys.stderr.write(f"result: exit {combined_exit([d['exit'] for _, d in results])}\n")
    return combined_exit([d["exit"] for _, d in results])
