#!/usr/bin/env python3
"""Run a command and save its real terminal output as an SVG image for the docs.

Usage: python3 scripts/term_svg.py OUT.svg [--title T] [--show "shown command"] [--tail N] -- CMD ARGS...

Per-test durations are removed from the output so no timing figures reach the docs.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import subprocess
import sys

# Visual tokens for the terminal frame; kept together so the images share one look.
THEME = {
    "bg": "#101b18", "bar": "#182824", "fg": "#d9e4df", "dim": "#7f958d",
    "prompt": "#e8a23a", "ok": "#7fb6a4", "bad": "#e0705c",
    "font": "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
    "size": 14, "line": 20, "pad": 18, "bar_h": 30, "char_w": 8.4, "min_cols": 72,
}
TIMING = re.compile(r" in \d+(\.\d+)?s\b")


def capture(cmd: list[str], tail: int, strip: list[str] = ()) -> list[str]:
    env = dict(os.environ, COLUMNS="88", NO_COLOR="1")
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False, timeout=600)
    lines = (proc.stdout + proc.stderr).rstrip("\n").splitlines()
    lines = [TIMING.sub("", ln.rstrip()) for ln in lines]
    for pattern in strip:
        lines = [re.sub(pattern, "", ln) for ln in lines]
    return lines[-tail:] if tail else lines


def colour(line: str, t: dict) -> str:
    if line.startswith("$ "):
        return t["prompt"]
    if line.strip() in ("OK", "[exit 0]") or line.startswith("OK "):
        return t["ok"]
    if line.startswith("# "):
        return t["dim"]
    if re.match(r"(FAILED|ERROR|Traceback|\[exit [1-9])", line):
        return t["bad"]
    return t["fg"]


def render(title: str, shown: str, lines: list[str], t: dict = THEME) -> str:
    body = [f"$ {shown}"] + lines
    cols = max([t["min_cols"]] + [len(x) for x in body])
    w = int(cols * t["char_w"] + 2 * t["pad"])
    h = t["bar_h"] + 2 * t["pad"] + len(body) * t["line"]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{html.escape(title)}">',
        f"<title>{html.escape(title)}</title>",
        f'<rect width="{w}" height="{h}" rx="10" fill="{t["bg"]}"/>',
        f'<path d="M0 10a10 10 0 0 1 10-10h{w - 20}a10 10 0 0 1 10 10v{t["bar_h"] - 10}H0z" fill="{t["bar"]}"/>',
    ]
    for i, c in enumerate((t["bad"], t["prompt"], t["ok"])):
        out.append(f'<circle cx="{t["pad"] + i * 18}" cy="{t["bar_h"] // 2}" r="5" fill="{c}"/>')
    out.append(f'<text x="{w // 2}" y="{t["bar_h"] // 2 + 4}" fill="{t["dim"]}" font-family="{t["font"]}" '
               f'font-size="12" text-anchor="middle">{html.escape(title)}</text>')
    out.append(f'<g font-family="{t["font"]}" font-size="{t["size"]}">')
    for i, line in enumerate(body):
        y = t["bar_h"] + t["pad"] + (i + 1) * t["line"] - 5
        # Built outside the f-string: a backslash inside an f-string expression is a SyntaxError before Python 3.12.
        esc = html.escape(line).replace(" ", "\u00a0")
        out.append(f'<text x="{t["pad"]}" y="{y}" fill="{colour(line, t)}">{esc}</text>')
    out.append("</g></svg>")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out")
    ap.add_argument("--title", default="qnx-parity")
    ap.add_argument("--show", help="command text to display (default: the command run)")
    ap.add_argument("--tail", type=int, default=0, help="keep only the last N lines")
    ap.add_argument("--strip", action="append", default=[], help="regex removed from every line (repeatable)")
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv or argv.index("--") == len(argv) - 1:
        ap.error("missing command after --")
    cut = argv.index("--")
    a, cmd = ap.parse_args(argv[:cut]), argv[cut + 1:]
    lines = capture(cmd, a.tail, a.strip)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(render(a.title, a.show or " ".join(cmd), lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
