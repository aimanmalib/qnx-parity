"""The README image and the submission gallery: sizes, captions and the tables that list them.

No browser needed: images are checked from their PNG header, text against gallery.json.
"""
import importlib.util
import json
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GALLERY = ROOT / "docs" / "gallery" / "devpost"
CFG = json.loads((GALLERY / "gallery.json").read_text(encoding="utf-8"))


def png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise AssertionError(f"{path.name} is not a PNG")
    return struct.unpack(">II", head[16:24])


def load_script():
    spec = importlib.util.spec_from_file_location("report_shots", ROOT / "scripts" / "report_shots.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class GalleryImages(unittest.TestCase):
    def test_at_least_three_cards(self):
        self.assertGreaterEqual(len(CFG["cards"]), 3)

    def test_every_card_is_a_png_of_the_form_size(self):
        w, h = CFG["size"]
        self.assertEqual(w * 2, h * 3)  # 3:2
        for card in CFG["cards"]:
            path = GALLERY / f"{card['id']}.png"
            with self.subTest(card=card["id"]):
                self.assertEqual(png_size(path), (w, h))
                self.assertLessEqual(path.stat().st_size, CFG["max_bytes"])

    def test_no_stray_images(self):
        listed = {f"{c['id']}.png" for c in CFG["cards"]}
        self.assertEqual({p.name for p in GALLERY.glob("*.png")}, listed)

    def test_file_names_sort_in_form_order(self):
        ids = [c["id"] for c in CFG["cards"]]
        self.assertEqual(ids, sorted(ids, key=lambda i: int(i.split("-", 1)[0])))
        self.assertEqual([int(i.split("-", 1)[0]) for i in ids], list(range(1, len(ids) + 1)))

    def test_readme_image_is_small_and_used(self):
        shot = ROOT / CFG["readme_shot"]["path"]
        self.assertLessEqual(shot.stat().st_size, CFG["readme_shot"]["max_bytes"])
        w, _ = png_size(shot)
        self.assertGreater(w, 0)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        results = readme.split("## Results on QNX 8.0", 1)[1].split("\n## ", 1)[0]
        self.assertIn(CFG["readme_shot"]["path"], results)
        self.assertIn("docs/report/parity-report.html", results)


class GalleryText(unittest.TestCase):
    def test_captions_fit_the_form(self):
        for card in CFG["cards"]:
            with self.subTest(card=card["id"]):
                self.assertLessEqual(len(card["caption"]), CFG["caption_max"])
                self.assertTrue(card["title"].strip())

    def test_caption_numbers_come_from_the_source(self):
        for card in CFG["cards"]:
            source = (ROOT / card["source"]).read_text(encoding="utf-8")
            for number in re.findall(r"\d+(?:\.\d+)?", card["caption"]):
                with self.subTest(card=card["id"], number=number):
                    self.assertRegex(source, rf"(?<![\d.]){re.escape(number)}(?![\d])")

    def test_sources_exist(self):
        for card in CFG["cards"]:
            self.assertTrue((ROOT / card["source"]).is_file(), card["source"])
            if card["kind"] == "svg":
                self.assertTrue((ROOT / card["file"]).is_file(), card["file"])
            else:
                self.assertEqual(card["kind"], "page")
                self.assertEqual(card["source"], CFG["report"])

    def test_borang_lists_every_card_with_its_caption(self):
        borang = (ROOT / "docs" / "hantar" / "BORANG.md").read_text(encoding="utf-8")
        for card in CFG["cards"]:
            self.assertIn(f"| `{card['id']}.png` | {card['caption']} |", borang)

    def test_tables_are_up_to_date(self):
        mod = load_script()
        for path, new in mod.text_targets(CFG).items():
            with self.subTest(path=path.name):
                self.assertEqual(path.read_text(encoding="utf-8"), new,
                                 "run python3 scripts/report_shots.py --text")

    def test_script_imports_without_a_browser(self):
        load_script()
        self.assertNotIn("playwright", sys.modules)

    def test_card_markup_escapes_text_and_uses_report_palette(self):
        mod = load_script()
        card = {"id": "x", "title": "<img src=x onerror=alert(1)>", "source": "a&b", "lang": "en"}
        out = mod.card_html(CFG, card, b"\x89PNG", mod.palette())
        self.assertNotIn("<img src=x", out)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", out)
        self.assertIn("--amber", out)
        self.assertNotRegex(out, r"(?i)<script|<link|@import|url\(http")


class ReadmeHead(unittest.TestCase):
    def test_judges_step_names_the_report_and_head_is_kept(self):
        lines = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
        self.assertTrue(any("youtu.be/ccCq7MljCbs" in ln for ln in lines[:25]))
        judges = next(i for i, ln in enumerate(lines) if ln == "## Judges in 2 minutes")
        self.assertLess(judges, 60)
        step4 = next(ln for ln in lines[judges:] if ln.startswith("4. "))
        self.assertIn("docs/report/parity-report.html", step4)


if __name__ == "__main__":
    unittest.main()
