#!/usr/bin/env python3
"""Build the summary table in examples/README.md from the committed example results.

Usage: python3 scripts/examples_table.py [--write]

Without --write the table is printed. With --write the block between the table markers in
examples/README.md is replaced. tests/test_examples.py fails when the README table and the
committed results disagree, so every number in the table comes from the results themselves.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
README = EXAMPLES / "README.md"
BEGIN, END = "<!-- table:begin -->", "<!-- table:end -->"
NEEDS_REASON = ("qnx-only-fail", "missing-on-qnx")


def folders() -> list[Path]:
    return sorted(p for p in EXAMPLES.iterdir() if (p / "qnx").is_dir() and (p / "linux").is_dir())


def summary(folder: Path) -> dict:
    proc = subprocess.run([sys.executable, "-m", "qnxparity", "compare", str(folder), "--format", "json"],
                          cwd=ROOT, capture_output=True, text=True, check=False)
    data = json.loads(proc.stdout)
    recipe = tomllib.loads((ROOT / "recipes" / f"{data['recipe']}.toml").read_text(encoding="utf-8"))
    meta = json.loads((folder / "qnx" / "run.json").read_text(encoding="utf-8"))
    counts = data["counts"]
    differing = sum(counts[c] for c in NEEDS_REASON)
    return {
        "name": data["recipe"],
        "url": f"{recipe['source']['git']}/tree/{data['rev']}",
        "rev": data["rev"][:7],
        "format": f"{meta['format']} ({len(meta['files'])} file{'s' if len(meta['files']) != 1 else ''})",
        "tests": sum(counts.values()),
        "both_pass": counts["both-pass"],
        "both_fail": counts["both-fail"],
        "explained": differing - len(data["unexplained"]),
        "unexplained": len(data["unexplained"]),
    }


def table() -> str:
    rows = ["| Recipe | Upstream commit | Results | Tests | Pass on both | Fail on both (upstream baseline) "
            "| QNX-only, explained | Unexplained |",
            "|---|---|---|---:|---:|---:|---:|---:|"]
    for folder in folders():
        s = summary(folder)
        rows.append(f"| [{s['name']}]({s['name']}/REPORT.md) | [`{s['rev']}`]({s['url']}) | {s['format']} "
                    f"| {s['tests']} | {s['both_pass']} | {s['both_fail']} | {s['explained']} | {s['unexplained']} |")
    return "\n".join(rows)


def current() -> str:
    text = README.read_text(encoding="utf-8")
    return text.split(BEGIN, 1)[1].split(END, 1)[0].strip()


def main(argv: list[str]) -> int:
    new = table()
    if "--write" not in argv:
        print(new)
        return 0
    text = README.read_text(encoding="utf-8")
    head, rest = text.split(BEGIN, 1)
    README.write_text(f"{head}{BEGIN}\n{new}\n{END}{rest.split(END, 1)[1]}", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
