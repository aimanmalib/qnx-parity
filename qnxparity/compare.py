"""Load two run folders and classify every test id into one comparison class."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from qnxparity.config import defaults
from qnxparity.model import ParseError, Result, merge
from qnxparity.parse import detect, parse_file


class RunError(ValueError):
    """A run folder cannot be read (no result files, unreadable metadata)."""


@dataclass
class Run:
    """The normalised results of one suite run on one target."""

    path: str
    results: dict[str, Result]
    fingerprint: str = ""
    meta: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Row:
    id: str
    cls: str
    linux: str | None  # outcome on Linux, None when missing
    qnx: str | None
    detail: str = ""   # QNX failure detail when there is one, else the Linux one


def _result_files(folder: Path, results_dir: str) -> list[Path]:
    base = folder / results_dir if (folder / results_dir).is_dir() else folder
    files = []
    for path in sorted(p for p in base.rglob("*") if p.is_file()):
        try:
            detect(path)
        except ParseError:
            continue
        files.append(path)
    return files


def load_run(folder: str | Path) -> Run:
    """Read every result file of a run folder (layout in defaults.toml [run])."""
    cfg = defaults()["run"]
    folder = Path(folder)
    if not folder.is_dir():
        raise RunError(f"{folder}: not a folder")
    meta: dict = {}
    meta_path = folder / cfg["meta"]
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise RunError(f"{meta_path}: {exc}") from None
        if not isinstance(meta, dict):
            raise RunError(f"{meta_path}: expected a JSON object")
    fmt = meta.get("format")
    files = _result_files(folder, cfg["results_dir"])
    if not files:
        raise RunError(f"{folder}: no result files found")
    results: list[Result] = []
    for path in files:
        results.extend(parse_file(path, fmt))
    fp_path = folder / cfg["fingerprint"]
    fingerprint = fp_path.read_text(encoding="utf-8", errors="replace").strip() if fp_path.is_file() else ""
    return Run(str(folder), {r.id: r for r in merge(results)}, fingerprint, meta)


def classify(linux: str | None, qnx: str | None) -> str:
    failing = set(defaults()["compare"]["failing"])
    if qnx is None:
        return "missing-on-qnx"
    if linux is None:
        return "missing-on-linux"
    lf, qf = linux in failing, qnx in failing
    if lf and qf:
        return "both-fail"
    if qf:
        return "qnx-only-fail"
    if lf:
        return "qnx-only-pass"
    return "both-pass"


def compare(linux: Run, qnx: Run) -> list[Row]:
    """One row per test id seen on either side, sorted by id."""
    rows = []
    for tid in sorted(set(linux.results) | set(qnx.results)):
        lr, qr = linux.results.get(tid), qnx.results.get(tid)
        lo, qo = (lr.outcome if lr else None), (qr.outcome if qr else None)
        detail = (qr.detail if qr else "") or (lr.detail if lr else "")
        rows.append(Row(tid, classify(lo, qo), lo, qo, detail))
    return rows


def needs_reason(row: Row) -> bool:
    return row.cls in defaults()["compare"]["needs_reason"]
