"""automake ``.trs`` files written by the parallel test harness (``make check``).

Each file belongs to one test script; its id is the file name without ``.trs``. A file written by
the TAP driver carries one ``:test-result:`` line per test point; those get ids ``<script>#<n>``.
Keywords map to outcomes through the ``[trs]`` table in defaults.toml.
"""

from __future__ import annotations

import os

from qnxparity.config import defaults
from qnxparity.model import ParseError, Result, merge

FIELD = ":test-result:"


def parse(text: str, source: str = "<trs>") -> list[Result]:
    table = defaults()["trs"]
    base = os.path.basename(source)
    script = base[: -len(".trs")] if base.endswith(".trs") else base
    found: list[tuple[int, str, str]] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.startswith(FIELD):
            continue
        words = line[len(FIELD) :].split(None, 1)
        if not words:
            raise ParseError(source, "empty :test-result: line", lineno)
        keyword = words[0]
        if keyword not in table:
            raise ParseError(source, f"unknown test result {keyword!r}", lineno)
        found.append((lineno, table[keyword], words[1].strip() if len(words) > 1 else ""))
    if not found:
        raise ParseError(source, "no :test-result: line")
    if len(found) == 1:
        return [Result(script, found[0][1], found[0][2])]
    return merge(Result(f"{script}#{n}", kind, detail) for n, (_, kind, detail) in enumerate(found, 1))
