"""Remove test durations, host names and working-folder paths from text a run writes to disk.

Patterns live in defaults.toml [normalise].
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from qnxparity.config import defaults


@lru_cache(maxsize=1)
def _patterns() -> tuple[tuple[re.Pattern, str], ...]:
    return tuple((re.compile(rx), rep) for rx, rep in defaults()["normalise"]["patterns"])


def scrub(text: str, tree: str | None = None) -> str:
    """``text`` without durations and host names; with ``tree``, paths into that source folder made relative."""
    for rx, rep in _patterns():
        text = rx.sub(rep, text)
    if tree:
        prefix = defaults()["normalise"]["source_prefix"].replace("{tree}", re.escape(tree))
        text = re.sub(prefix, "", text)
    return text


def scrub_file(path: Path, tree: str | None = None) -> None:
    text = path.read_text(encoding="utf-8", errors="replace")
    clean = scrub(text, tree)
    if clean != text:
        path.write_text(clean, encoding="utf-8")
