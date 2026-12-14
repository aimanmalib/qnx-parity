#!/usr/bin/env python3
"""Build docs/report/parity-report.html from the committed example results.

Usage: python3 scripts/parity_report.py [--write | --check]

Without an option the page is printed. --write replaces the committed file; --check exits 1 when the
committed file differs from what the results give now (same pattern as scripts/examples_table.py).
The page names no commit of this repository: a committed file cannot know the commit that holds it.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import examples_table  # noqa: E402  (scripts/ sibling)

ROOT = examples_table.ROOT
sys.path.insert(0, str(ROOT))
from qnxparity import commands, htmlreport  # noqa: E402
from qnxparity.config import defaults  # noqa: E402

OUTPUT = ROOT / "docs" / "report" / "parity-report.html"


def page() -> str:
    items = []
    for folder in examples_table.folders():
        cfg = defaults()
        data = commands.evaluate(folder / cfg["run"]["linux"], folder / cfg["run"]["qnx"],
                                 folder / cfg["exceptions"]["file"], False)
        row = examples_table.summary(folder, data)
        items.append((data, {"url": row["url"], "format": row["format"]}))
    return htmlreport.render(items, committed=True)


def main(argv: list[str]) -> int:
    text = page()
    if "--write" in argv:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(text, encoding="utf-8")
        return 0
    if "--check" in argv:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != text:
            print(f"{OUTPUT.relative_to(ROOT)} is out of date: run python3 scripts/parity_report.py --write",
                  file=sys.stderr)
            return 1
        return 0
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
