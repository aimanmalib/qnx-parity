"""Remove test durations from text a run writes to disk (patterns in defaults.toml [normalise])."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from qnxparity.config import defaults


@lru_cache(maxsize=1)
def _patterns() -> tuple[tuple[re.Pattern, str], ...]:
    return tuple((re.compile(rx), rep) for rx, rep in defaults()["normalise"]["patterns"])


def scrub(text: str) -> str:
    for rx, rep in _patterns():
        text = rx.sub(rep, text)
    return text


def scrub_file(path: Path) -> None:
    text = path.read_text(encoding="utf-8", errors="replace")
    clean = scrub(text)
    if clean != text:
        path.write_text(clean, encoding="utf-8")
