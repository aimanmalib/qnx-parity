"""Result-file parsers. Each returns a list of :class:`qnxparity.model.Result` with unique ids."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from qnxparity.config import defaults
from qnxparity.model import ParseError, Result
from qnxparity.parse import junit, tap, trs

PARSERS: dict[str, Callable[[str, str], list[Result]]] = {
    "junit": junit.parse,
    "tap": tap.parse,
    "trs": trs.parse,
}


def detect(path: str | Path) -> str:
    """Format name for ``path`` from the ``[formats]`` suffix lists in defaults.toml."""
    name = Path(path).name.lower()
    for fmt, suffixes in defaults()["formats"].items():
        if any(name.endswith(s) for s in suffixes):
            return fmt
    raise ParseError(str(path), "cannot tell the result format from the file name; name it in the recipe")


def parse_file(path: str | Path, fmt: str | None = None) -> list[Result]:
    """Read one result file. ``fmt`` is ``junit``, ``tap`` or ``trs``; guessed from the name when omitted."""
    fmt = fmt or detect(path)
    if fmt not in PARSERS:
        raise ParseError(str(path), f"unknown format {fmt!r} (known: {', '.join(sorted(PARSERS))})")
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise ParseError(str(path), exc.strerror or "cannot read the file") from None
    return PARSERS[fmt](text, str(path))
