#!/usr/bin/env python3
"""Build the summary table in examples/README.md and README.md from the committed example results.

Usage: python3 scripts/examples_table.py [--write]

Without --write the table is printed. With --write the block between the table markers in each
README is replaced. tests/test_examples.py fails when a README table and the committed results
disagree, so every number in the table comes from the results themselves.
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
# Each README that carries the table, with the prefix its links need to reach examples/<name>/.
READMES = {README: "", ROOT / "README.md": "examples/"}
BEGIN, END = "<!-- table:begin -->", "<!-- table:end -->"
NEEDS_REASON = ("qnx-only-fail", "missing-on-qnx")


def folders() -> list[Path]:
    return sorted(p for p in EXAMPLES.iterdir() if (p / "qnx").is_dir() and (p / "linux").is_dir())


def report(folder: Path) -> dict:
    """The JSON report of one committed example, as `qnx-parity compare --format json` prints it."""
    proc = subprocess.run([sys.executable, "-m", "qnxparity", "compare", str(folder), "--format", "json"],
                          cwd=ROOT, capture_output=True, text=True, check=False)
    return json.loads(proc.stdout)


def summary(folder: Path, data: dict | None = None) -> dict:
    data = data if data is not None else report(folder)
    recipe = tomllib.loads((ROOT / "recipes" / f"{data['recipe']}.toml").read_text(encoding="utf-8"))
    meta = json.loads((folder / "qnx" / "run.json").read_text(encoding="utf-8"))
    counts = data["counts"]
    differing = sum(counts[c] for c in NEEDS_REASON)
    return {
        "name": data["recipe"],
        "url": f"{recipe['source']['git']}/tree/{data['rev']}",
        "rev": data["rev"][:7],
        "format": f"{meta['format']} ({len(meta['files'])} file{'s' if len(meta['files']) != 1 else ''})"
                  + ("; QNX side imported" if meta.get("imported") else ""),
        "tests": sum(counts.values()),
        "both_pass": counts["both-pass"],
        "both_fail": counts["both-fail"],
        "explained": differing - len(data["unexplained"]),
        "unexplained": len(data["unexplained"]),
    }


def table(prefix: str = "") -> str:
    rows = ["| Recipe | Upstream commit | Results | Tests | Pass or skip on both | Fail on both (upstream baseline) "
            "| QNX-only, explained | Unexplained |",
            "|---|---|---|---:|---:|---:|---:|---:|"]
    for folder in folders():
        s = summary(folder)
        rows.append(f"| [{s['name']}]({prefix}{s['name']}/REPORT.md) | [`{s['rev']}`]({s['url']}) | {s['format']} "
                    f"| {s['tests']} | {s['both_pass']} | {s['both_fail']} | {s['explained']} | {s['unexplained']} |")
    return "\n".join(rows)


def current(readme: Path = README) -> str:
    text = readme.read_text(encoding="utf-8")
    return text.split(BEGIN, 1)[1].split(END, 1)[0].strip()


def main(argv: list[str]) -> int:
    if "--write" not in argv:
        print(table())
        return 0
    for readme, prefix in READMES.items():
        text = readme.read_text(encoding="utf-8")
        head, rest = text.split(BEGIN, 1)
        readme.write_text(f"{head}{BEGIN}\n{table(prefix)}\n{END}{rest.split(END, 1)[1]}", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
