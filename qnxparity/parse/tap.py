"""TAP version 13 and 14 (Test Anything Protocol), including indented subtests.

* ``ok`` / ``not ok`` → pass / fail; ``# SKIP`` → skip; ``# TODO`` → ``[tap]`` values in defaults.toml.
* A subtest's points are indented four spaces and come before the parent's own line; their ids are
  ``parent::child``.
* The id is the description, or ``#<number>`` when a point has none.
* ``Bail out!`` and a plan that does not match the points seen add an ``error`` result, so a suite that
  stopped early on one platform shows up in the comparison instead of looking shorter.
* YAML diagnostic blocks are skipped except for a ``message:`` or ``error:`` line used as detail;
  ``duration_ms`` and other timing keys are dropped.
"""

from __future__ import annotations

import dataclasses
import re

from qnxparity.config import defaults
from qnxparity.model import ParseError, Result, merge, short

POINT = re.compile(r"^(not ok|ok)\b\s*(\d+)?\s*(.*)$")
PLAN = re.compile(r"^1\.\.(\d+)\s*(?:#\s*(.*))?$")
DIRECTIVE = re.compile(r"^\s*(skip|todo)\S*\s*(.*)$", re.IGNORECASE)
SUBTEST = re.compile(r"^#\s*Subtest:\s*(.*)$")
DETAIL_KEYS = ("message:", "error:")
BLOCK_MARKERS = ("|", "|-", "|+", ">", ">-", ">+", "")


def split_description(rest: str) -> tuple[str, str | None, str]:
    """Description (unescaped), directive (``skip``/``todo``/None) and directive text."""
    desc, comment, i = [], None, 0
    while i < len(rest):
        ch = rest[i]
        if ch == "\\" and i + 1 < len(rest) and rest[i + 1] in "\\#":
            desc.append(rest[i + 1])
            i += 2
            continue
        if ch == "#":
            comment = rest[i + 1 :]
            break
        desc.append(ch)
        i += 1
    text = "".join(desc).strip()
    if text.startswith("-"):
        text = text[1:].strip()
    match = DIRECTIVE.match(comment or "")
    if not match:
        return text, None, ""
    return text, match.group(1).lower(), match.group(2).strip()


def point_outcome(ok: bool, directive: str | None) -> str:
    cfg = defaults()["tap"]
    if directive == "skip":
        return "skip"
    if directive == "todo":
        return cfg["todo_ok"] if ok else cfg["todo_not_ok"]
    return "pass" if ok else "fail"


def indent_of(line: str) -> int:
    expanded = line.expandtabs(4)
    return len(expanded) - len(expanded.lstrip(" "))


class _Reader:
    def __init__(self, source: str) -> None:
        self.source = source
        self.pending: dict[int, list[Result]] = {}  # points per level, waiting for their parent
        self.names: dict[int, str] = {}  # "# Subtest:" names, used only for orphaned subtests
        self.plan: int | None = None
        self.top_points = 0
        self.skip_all = False
        self.seen = False
        self.bailed = ""

    def point(self, level: int, match: re.Match, lineno: int) -> None:
        self.seen = True
        ok = match.group(1) == "ok"
        number = match.group(2)
        desc, directive, why = split_description(match.group(3))
        test_id = desc or f"#{number or len(self.pending.get(level, [])) + 1}"
        detail = why if directive else ""
        children = self.pending.pop(level + 1, [])
        bucket = self.pending.setdefault(level, [])
        bucket.extend(dataclasses.replace(c, id=f"{test_id}::{c.id}") for c in children)
        bucket.append(Result(test_id, point_outcome(ok, directive), short(detail)))
        if level == 0:
            self.top_points += 1

    def set_detail(self, level: int, text: str) -> None:
        bucket = self.pending.get(level)
        if bucket and not bucket[-1].detail and text:
            bucket[-1] = dataclasses.replace(bucket[-1], detail=short(text.strip("'\"")))

    def finish(self) -> list[Result]:
        if not self.seen and self.plan is None and not self.bailed:
            raise ParseError(self.source, "no TAP test points or plan found")
        results: list[Result] = []
        for level in sorted(self.pending, reverse=True):
            if level == 0:
                continue
            parent = self.names.get(level) or self.names.get(level - 1) or ""
            prefix = f"{parent}::" if parent else ""
            results.extend(dataclasses.replace(r, id=prefix + r.id) for r in self.pending[level])
        results = self.pending.get(0, []) + results
        if self.bailed:
            results.append(Result("(bail out)", "error", short(self.bailed)))
        elif self.plan is None and not self.skip_all:
            results.append(Result("(plan)", "error", "no plan line: the suite may have stopped early"))
        elif self.plan is not None and self.plan != self.top_points:
            results.append(Result("(plan)", "error", f"planned {self.plan} tests, saw {self.top_points}"))
        return merge(results)


def parse(text: str, source: str = "<tap>") -> list[Result]:
    reader = _Reader(source)
    yaml_indent: int | None = None
    yaml_level = 0
    want_next = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        stripped = line.strip()
        indent = indent_of(line)
        if yaml_indent is not None:
            if stripped == "..." and indent <= yaml_indent:
                yaml_indent, want_next = None, False
            elif want_next:
                reader.set_detail(yaml_level, stripped)
                want_next = False
            elif indent == yaml_indent and stripped.startswith(DETAIL_KEYS):
                value = stripped.split(":", 1)[1].strip()
                if value in BLOCK_MARKERS:
                    want_next = True
                else:
                    reader.set_detail(yaml_level, value)
            continue
        level = indent // 4
        if stripped == "---" and reader.seen:
            yaml_indent, yaml_level = indent, level
            continue
        if stripped.startswith("Bail out!"):
            reader.bailed = stripped[len("Bail out!") :].strip() or "the test suite bailed out"
            break
        match = POINT.match(stripped)
        if match:
            reader.point(level, match, lineno)
            continue
        plan = PLAN.match(stripped)
        if plan and level == 0:
            if reader.plan is not None:
                raise ParseError(source, "a second top-level plan line", lineno)
            reader.plan = int(plan.group(1))
            reader.skip_all = reader.plan == 0
            continue
        sub = SUBTEST.match(stripped)
        if sub:
            reader.names[level] = reader.names[level + 1] = sub.group(1).strip()
    return reader.finish()
