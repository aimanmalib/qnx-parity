"""The exceptions file: one written reason for each test that fails only on QNX.

    [[exception]]
    match = "suite::test_name"          # a test id, or a glob such as "suite::test_mmap_*"
    class = "platform-difference"       # see defaults.toml [exceptions] classes
    reason = "At least one full sentence explaining why."
    link = "https://..."                # optional

An entry whose class or reason is still empty (as written by ``explain --draft``) is incomplete: it is
reported and explains nothing. A malformed file raises :class:`ExceptionsError` with line numbers.
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path

from qnxparity.compare import Row, needs_reason
from qnxparity.config import defaults

_HEADER = re.compile(r"^[ \t]*\[\[[ \t]*exception[ \t]*\]\]", re.MULTILINE)


class ExceptionsError(ValueError):
    """The exceptions file is not valid TOML or an entry has a wrong key, type or class."""


@dataclass(frozen=True)
class Entry:
    match: str
    cls: str
    reason: str
    link: str = ""
    line: int = 0      # line of the entry's [[exception]] header, 0 when unknown

    def problem(self) -> str:
        """Why the entry is incomplete, or "" when it can explain a failure."""
        cfg = defaults()["exceptions"]
        if not self.cls:
            return "class is empty"
        if len(self.reason.strip()) < int(cfg["reason_min"]):
            return f"reason is shorter than {cfg['reason_min']} characters"
        return ""

    def matches(self, test_id: str) -> bool:
        return self.match == test_id or fnmatchcase(test_id, self.match)


@dataclass
class Verdict:
    explained: dict[str, Entry] = field(default_factory=dict)   # test id -> entry
    unexplained: list[Row] = field(default_factory=list)
    stale: list[Entry] = field(default_factory=list)
    incomplete: list[Entry] = field(default_factory=list)


def _lines(text: str) -> list[int]:
    return [text.count("\n", 0, m.start()) + 1 for m in _HEADER.finditer(text)]


def parse(text: str, source: str = "exceptions.toml") -> list[Entry]:
    cfg = defaults()["exceptions"]
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ExceptionsError(f"{source}: {exc}") from None
    extra = sorted(set(data) - {"exception"})
    if extra:
        raise ExceptionsError(f"{source}: unknown top-level key(s) {', '.join(extra)}; use [[exception]] tables")
    items = data.get("exception", [])
    if not isinstance(items, list):
        raise ExceptionsError(f"{source}: 'exception' must be an array of tables ([[exception]])")
    lines = _lines(text)
    entries, errors = [], []
    for i, item in enumerate(items):
        line = lines[i] if i < len(lines) else 0
        where = f"{source}:{line}" if line else f"{source}: exception #{i + 1}"
        bad = [k for k in item if k not in cfg["keys"]]
        if bad:
            errors.append(f"{where}: unknown key(s) {', '.join(sorted(bad))} (allowed: {', '.join(cfg['keys'])})")
            continue
        wrong = [k for k, v in item.items() if not isinstance(v, str)]
        if wrong:
            errors.append(f"{where}: {', '.join(wrong)} must be a string")
            continue
        match, cls = item.get("match", "").strip(), item.get("class", "").strip()
        if not match:
            errors.append(f"{where}: match is missing or empty")
            continue
        if cls and cls not in cfg["classes"]:
            errors.append(f"{where}: class {cls!r} is not one of {', '.join(cfg['classes'])}")
            continue
        entries.append(Entry(match, cls, item.get("reason", ""), item.get("link", ""), line))
    if errors:
        raise ExceptionsError("\n".join(errors))
    return entries


def load(path: str | Path) -> list[Entry]:
    """Entries from ``path``; a missing file means no exceptions."""
    path = Path(path)
    if not path.exists():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ExceptionsError(f"{path}: {exc}") from None
    return parse(text, str(path))


def evaluate(rows: list[Row], entries: list[Entry]) -> Verdict:
    """Match entries against the rows that need a reason. The first complete matching entry wins."""
    verdict = Verdict(incomplete=[e for e in entries if e.problem()])
    complete = [e for e in entries if not e.problem()]
    used: set[int] = set()
    for row in rows:
        if not needs_reason(row):
            continue
        for idx, entry in enumerate(complete):
            if entry.matches(row.id):
                verdict.explained[row.id] = entry
                used.add(idx)
                break
        else:
            verdict.unexplained.append(row)
    verdict.stale = [e for i, e in enumerate(complete) if i not in used]
    return verdict


def toml_string(value: str) -> str:
    """A TOML basic string for ``value`` (JSON escapes are valid TOML escapes; DEL is escaped too)."""
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def draft(rows: list[Row]) -> str:
    """Incomplete entries for ``rows``, to append to the exceptions file and fill in by hand."""
    out = []
    for row in rows:
        seen = f"linux={row.linux or 'missing'} qnx={row.qnx or 'missing'}"
        out.append(f"\n# {row.cls}: {seen}")
        if row.detail:
            out.append(f"# {' '.join(row.detail.split())}")
        out.append("[[exception]]")
        out.append(f"match = {toml_string(row.id)}")
        out.append('class = ""   # ' + " | ".join(defaults()["exceptions"]["classes"]))
        out.append('reason = ""')
    return "\n".join(out) + "\n" if out else ""
