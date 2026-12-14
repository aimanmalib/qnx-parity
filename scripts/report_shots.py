#!/usr/bin/env python3
"""Screenshots of the committed parity report: the README image and the submission gallery.

  python3 scripts/report_shots.py --text           rewrite the gallery tables (BORANG.md + gallery README)
  python3 scripts/report_shots.py --check-text     exit 1 when those tables differ from gallery.json
  python3 scripts/report_shots.py --render         render docs/media/parity-report.png and every gallery card

All text, sizes and clips live in docs/gallery/devpost/gallery.json. Only --render needs Playwright
(imported there and nowhere else), so the unit tests and CI run without a browser. Colours come from
the report's own stylesheet (qnxparity/report.css), so the cards and the report share one palette.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GALLERY = ROOT / "docs" / "gallery" / "devpost"
CONFIG = GALLERY / "gallery.json"
BORANG = ROOT / "docs" / "hantar" / "BORANG.md"
GALLERY_README = GALLERY / "README.md"
REPORT_CSS = ROOT / "qnxparity" / "report.css"
BEGIN, END = "<!-- gallery:begin -->", "<!-- gallery:end -->"


def load() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def table(cfg: dict) -> str:
    rows = ["| Image | Caption | Source |", "|---|---|---|"]
    for c in cfg["cards"]:
        rows.append(f"| `{c['id']}.png` | {c['caption']} | `{c['source']}` |")
    return "\n".join(rows)


def splice(text: str, block: str) -> str:
    head, sep, rest = text.partition(BEGIN)
    if not sep or END not in rest:
        raise SystemExit(f"markers {BEGIN} … {END} missing")
    return head + BEGIN + "\n" + block + "\n" + END + rest.split(END, 1)[1]


def text_targets(cfg: dict) -> dict[Path, str]:
    block = table(cfg)
    return {p: splice(p.read_text(encoding="utf-8"), block) for p in (BORANG, GALLERY_README)}


def palette() -> str:
    """The :root block of the report stylesheet (colour and font tokens)."""
    m = re.search(r":root\s*\{.*?\}", REPORT_CSS.read_text(encoding="utf-8"), re.S)
    if not m:
        raise SystemExit("no :root block in qnxparity/report.css")
    return m.group(0)


CARD_CSS = """
* { box-sizing: border-box; }
html, body { margin: 0; width: %(w)dpx; height: %(h)dpx; overflow: hidden; background: var(--ink); color: var(--text); font-family: var(--sans); }
.card { display: grid; grid-template-rows: auto minmax(0, 1fr) auto; gap: 28px; width: 100%%; height: 100%%; padding: 56px 64px 40px; }
.head { display: flex; justify-content: space-between; align-items: baseline; gap: 32px; }
h1 { margin: 0; font-size: 50px; line-height: 1.1; font-weight: 650; letter-spacing: -.02em; }
.mark { margin: 0; font: 600 24px/1 var(--mono); color: var(--amber); white-space: nowrap; }
.shot { min-height: 0; display: flex; align-items: flex-start; justify-content: center; }
.shot img { display: block; max-width: 100%%; max-height: 100%%; object-fit: contain; border: 1px solid var(--rule); border-radius: 10px; }
.src { margin: 0; color: var(--muted); font: 400 20px/1.3 var(--mono); }
"""


def card_html(cfg: dict, card: dict, png: bytes, css_root: str) -> str:
    w, h = cfg["size"]
    data = base64.b64encode(png).decode("ascii")
    return (
        f'<!doctype html><html lang="{html.escape(card.get("lang", "en"))}"><head><meta charset="utf-8">'
        f"<style>{css_root}{CARD_CSS % {'w': w, 'h': h}}</style></head><body><div class=\"card\">"
        f'<div class="head"><h1>{html.escape(card["title"])}</h1><p class="mark">qnx-parity</p></div>'
        f'<div class="shot"><img alt="" src="data:image/png;base64,{data}"></div>'
        f'<p class="src">{html.escape(card["source"])}</p></div></body></html>'
    )


def clip_box(page, selectors: list[str], pad_bottom: int = 24) -> dict:
    """Union of the bounding boxes of every element matched by the selectors, in page coordinates."""
    box = page.evaluate(
        """(sels) => { let t = 1e9, l = 1e9, b = -1e9, r = -1e9;
          for (const s of sels) for (const e of document.querySelectorAll(s)) {
            const x = e.getBoundingClientRect();
            t = Math.min(t, x.top + scrollY); l = Math.min(l, x.left + scrollX);
            b = Math.max(b, x.bottom + scrollY); r = Math.max(r, x.right + scrollX); }
          return b < 0 ? null : {x: l, y: t, width: r - l, height: b - t}; }""",
        selectors,
    )
    if box is None:
        raise SystemExit(f"nothing matched {selectors}")
    pad = 24
    return {"x": max(0, box["x"] - pad), "y": max(0, box["y"] - pad),
            "width": box["width"] + 2 * pad, "height": box["height"] + pad + pad_bottom}


def page_shot(browser, cfg: dict, lang: str, selectors: list[str], scale: float, pad_bottom: int = 24) -> bytes:
    vw, vh = cfg["page_viewport"]
    ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=scale)
    pg = ctx.new_page()
    pg.goto((ROOT / cfg["report"]).as_uri())
    if lang == "ms":
        pg.click('label[for="l-ms"]')
    png = pg.screenshot(clip=clip_box(pg, selectors, pad_bottom), full_page=True)
    ctx.close()
    return png


def svg_shot(browser, path: Path) -> bytes:
    ctx = browser.new_context(device_scale_factor=2)
    pg = ctx.new_page()
    pg.goto(path.as_uri())
    png = pg.locator("svg").screenshot(omit_background=True)
    ctx.close()
    return png


def render(cfg: dict) -> list[Path]:
    from playwright.sync_api import sync_playwright  # only needed here

    css_root = palette()
    w, h = cfg["size"]
    out: list[Path] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        shot = cfg["readme_shot"]
        dest = ROOT / shot["path"]
        dest.write_bytes(page_shot(browser, cfg, "en", shot["clip"], 1))
        out.append(dest)
        frame = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
        for card in cfg["cards"]:
            if card["kind"] == "page":
                png = page_shot(browser, cfg, card.get("lang", "en"), card["clip"], 2, card.get("pad_bottom", 24))
            else:
                png = svg_shot(browser, ROOT / card["file"])
            pg = frame.new_page()
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / "card.html"
                f.write_text(card_html(cfg, card, png, css_root), encoding="utf-8")
                pg.goto(f.as_uri())
                pg.wait_for_load_state("load")
                dest = GALLERY / f"{card['id']}.png"
                pg.screenshot(path=str(dest), clip={"x": 0, "y": 0, "width": w, "height": h})
            pg.close()
            out.append(dest)
        frame.close()
        browser.close()
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--text", action="store_true", help="rewrite the gallery tables from gallery.json")
    g.add_argument("--check-text", action="store_true", help="exit 1 when the gallery tables are out of date")
    g.add_argument("--render", action="store_true", help="render the README image and the gallery cards")
    a = ap.parse_args(argv)
    cfg = load()
    if a.render:
        for path in render(cfg):
            print(f"{path.relative_to(ROOT)}  {path.stat().st_size} bytes")
        return 0
    stale = [p for p, new in text_targets(cfg).items() if p.read_text(encoding="utf-8") != new]
    if a.check_text:
        for p in stale:
            print(f"out of date: {p.relative_to(ROOT)} (run python3 scripts/report_shots.py --text)", file=sys.stderr)
        return 1 if stale else 0
    for p, new in text_targets(cfg).items():
        p.write_text(new, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
