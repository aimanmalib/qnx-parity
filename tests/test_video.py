"""The demo video's sources: every number and test name on screen comes from examples/, no timing
figure from the target is spoken or shown, and the terminal take's helper trims idle time correctly."""

import importlib.util
import json
import pathlib
import re
import unittest
from collections import Counter

from qnxparity.compare import compare, load_run

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIDEO = ROOT / "video"
DURATION = re.compile(r"\b\d+(?:\.\d+)? ?(?:ms|µs|us|ns|sec|secs|seconds|minutes?)\b", re.I)
PRIVATE = re.compile(r"/home/|wsl|makmal|aiman(?!malib/qnx-parity)", re.I)
DISCLOSURE = re.compile(r"\bAI\b|voice clone|generated", re.I)


def load(name):
    return json.loads((VIDEO / name).read_text(encoding="utf-8"))


def rows(example):
    folder = ROOT / "examples" / example
    return compare(load_run(folder / "linux"), load_run(folder / "qnx"))


def screen_words():
    film, script = load("filem.json"), load("skrip.json")
    texts = [v for v in film["teks"].values()]
    texts += [b[k] for b in script["baris"] for k in ("sari", "baca")]
    return texts + [(VIDEO / "index.tmpl").read_text(encoding="utf-8")]


class VideoNumbersTest(unittest.TestCase):
    def setUp(self):
        self.teks = load("filem.json")["teks"]

    def test_test_names_are_cjson_suite_order_and_the_one_difference(self):
        linux = load_run(ROOT / "examples/cjson/linux")
        self.assertEqual(self.teks["ujian"].split(","), list(linux.results))
        qnx_only = [r.id for r in rows("cjson") if r.cls == "qnx-only-fail"]
        self.assertEqual(qnx_only, [self.teks["ujian_beza"]])

    def test_recipe_counts_match_committed_results(self):
        total = 0
        for k, example in (("r1", "cjson"), ("r2", "googletest"), ("r3", "more-itertools")):
            with self.subTest(example=example):
                classes = Counter(r.cls for r in rows(example))
                n = sum(classes.values())
                total += n
                self.assertEqual(self.teks[f"{k}_ujian"], str(n))
                self.assertTrue(self.teks[f"{k}_nota"].startswith(f"{classes['both-pass']} pass on both"))
        self.assertTrue(self.teks["jumlah"].startswith(f"{total} tests."))
        self.assertIn(str(total), json.dumps(load("skrip.json")))

    def test_hook_counts_match_cjson(self):
        classes = Counter(r.cls for r in rows("cjson"))
        n = sum(classes.values())
        self.assertEqual(self.teks["kait_b"], f"{n - classes['qnx-only-fail']} of {n} tests pass.")

    def test_exception_class_is_the_committed_one(self):
        text = (ROOT / "examples/cjson/exceptions.toml").read_text(encoding="utf-8")
        self.assertIn(f'class = "{self.teks["kelas"]}"', text)
        for fact in ("CJSON_CIRCULAR_LIMIT", "ulimit -s 512", "all 30 misc_tests", "1000"):
            self.assertIn(fact, text)


class VideoPolicyTest(unittest.TestCase):
    def test_no_timing_figures_private_names_or_tool_labels(self):
        for text in screen_words() + [(VIDEO / "steps.txt").read_text(encoding="utf-8")]:
            self.assertIsNone(DURATION.search(text), text[:80])
            self.assertIsNone(PRIVATE.search(text), text[:80])
        for text in screen_words()[:-1]:
            self.assertIsNone(DISCLOSURE.search(text), text[:80])

    def test_every_line_is_placed_in_order_inside_the_film(self):
        film, script = load("filem.json"), load("skrip.json")
        ids = [b["id"] for b in script["baris"]]
        placed = [v["id"] for v in film["suara"]]
        self.assertEqual(placed, ids)
        starts = [v["mula"] for v in film["suara"]]
        self.assertEqual(starts, sorted(starts))
        self.assertLess(starts[-1], film["tempoh"])
        self.assertLess(film["tempoh"], 180)

    def test_terminal_cuts_are_in_take_order(self):
        t = load("filem.json")["teks"]
        cuts = [float(t[k]) for k in ("t1_m", "t2_m", "t3_m")]
        self.assertEqual(cuts, sorted(cuts))


class CastTrimTest(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("cast_trim", VIDEO / "cast_trim.py")
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)

    def test_long_gaps_are_capped_and_marks_follow(self):
        events = [[0.5, "o", "a"], [1.0, "o", "b"], [61.0, "o", "c"], [62.0, "o", "d"]]
        out, at = self.mod.trim(events, 1.5)
        self.assertEqual([e[0] for e in out], [0.5, 1.0, 2.5, 3.5])
        self.assertEqual(at(61.5), 3.0)
        self.assertEqual(at(0.8), 0.8)

    def test_short_gaps_are_kept(self):
        events = [[0.2, "o", "a"], [1.0, "o", "b"], [2.4, "o", "c"]]
        out, _ = self.mod.trim(events, 1.5)
        self.assertEqual(out, events)


class SrtTest(unittest.TestCase):
    def test_captions_become_numbered_srt_blocks_in_time_order(self):
        spec = importlib.util.spec_from_file_location("srt", VIDEO / "srt.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        page = ('<div id="cap-b-0" class="clip cap" data-start="61.25" data-duration="2.00" data-track-index="30"><span>B &amp; C</span></div>'
                '<div id="cap-a-0" class="clip cap" data-start="0.55" data-duration="1.00" data-track-index="30"><span>A</span></div>')
        self.assertEqual(mod.to_srt(mod.captions(page)),
                         "1\n00:00:00,550 --> 00:00:01,550\nA\n\n2\n00:01:01,250 --> 00:01:03,250\nB & C\n\n")


if __name__ == "__main__":
    unittest.main()
