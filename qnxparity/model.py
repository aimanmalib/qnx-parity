"""Normalised test results shared by every parser and by the comparison.

A result is a test id and an outcome. Durations are never stored: the parsers drop them on read.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from qnxparity.config import defaults


class ParseError(ValueError):
    """A result file could not be read. The message names the file and, when known, the line."""

    def __init__(self, source: str, message: str, line: int | None = None) -> None:
        where = f"{source}:{line}" if line else source
        super().__init__(f"{where}: {message}")
        self.source = source
        self.line = line


@dataclass(frozen=True)
class Result:
    id: str
    outcome: str
    detail: str = ""


def outcomes() -> tuple[str, ...]:
    """Valid outcomes, least to most severe (from ``defaults.toml`` [results])."""
    return tuple(defaults()["results"]["outcomes"])


def short(text: str | None) -> str:
    """First non-empty line of ``text``, cut to ``[results] detail_max`` characters."""
    limit = int(defaults()["results"]["detail_max"])
    for line in (text or "").splitlines():
        line = line.strip()
        if line:
            return line if len(line) <= limit else line[: limit - 3] + "..."
    return ""


def merge(results: Iterable[Result]) -> list[Result]:
    """Keep one result per id, in first-seen order; the most severe outcome wins.

    pytest, for example, reports a test that fails and then errors in teardown as two
    test cases with the same name.
    """
    rank = {name: i for i, name in enumerate(outcomes())}
    kept: dict[str, Result] = {}
    for res in results:
        if res.outcome not in rank:
            raise ValueError(f"unknown outcome {res.outcome!r} for {res.id!r}")
        old = kept.get(res.id)
        if old is None or rank[res.outcome] > rank[old.outcome]:
            kept[res.id] = res
    return list(kept.values())


def counts(results: Iterable[Result]) -> dict[str, int]:
    """Number of results per outcome, every outcome present (zero when absent)."""
    total = {name: 0 for name in outcomes()}
    for res in results:
        total[res.outcome] += 1
    return total
