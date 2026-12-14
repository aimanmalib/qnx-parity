"""HTML report: one self-contained page, every test one row, every QNX-only difference with its reason."""

import collections
import importlib.util
import pathlib
import re
import subprocess
import sys
import unittest

from qnxparity import htmlreport
from qnxparity.compare import Row, Run, compare, load_run
from qnxparity.config import defaults
from qnxparity.exceptions import Entry, evaluate
from qnxparity.report import RENDER, header, to_dict

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMMITTED = ROOT / "docs" / "report" / "parity-report.html"
EXTERNAL = re.compile(r"(?i)<script|<link[^>]*stylesheet|@import|url\(\s*['\"]?(?:https?:)?//")
DURATION = re.compile(r'time="|\b\d+(?:\.\d+)? ?(?:ms|µs|us|ns)\b|duration', re.IGNORECASE)
ROW = re.compile(r'<tr data-class="([a-z-]+)">')
INJECT = '<img src=x onerror="alert(1)">'
REASON = "QNX 8.0 starts the main thread with a smaller stack than Linux gives by default."


def _script():
    spec = importlib.util.spec_from_file_location("parity_report", ROOT / "scripts" / "parity_report.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sample(entries=None):
    rows = [Row("a", "both-pass", "pass", "pass"), Row(INJECT, "qnx-only-fail", "pass", "fail", INJECT),
            Row("c::x", "qnx-only-fail", "pass", "error"), Row("d", "both-fail", "fail", "fail"),
            Row("e", "missing-on-qnx", "pass", None)]
    if entries is None:
        entries = [Entry("c::x", "platform-difference", REASON, link="https://example.org/<x>")]
    linux = Run("l", {}, "Linux linux-host 6.8.0 x86_64", {"recipe": "demo", "rev": "0123abc"})
    qnx = Run("q", {}, "QNX qnx-target 8.0.0 x86pc x86_64", {})
    return to_dict(header(linux, qnx), rows, evaluate(rows, entries), False)


def _folders():
    return sorted(p for p in (ROOT / "examples").iterdir() if (p / "qnx").is_dir() and (p / "linux").is_dir())


class CommittedReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = COMMITTED.read_text(encoding="utf-8")

    def test_committed_file_is_what_the_generator_writes(self):
        self.assertEqual(self.html, _script().page(), "run python3 scripts/parity_report.py --write")

    def test_one_row_per_test_of_every_example(self):
        expected = collections.Counter()
        for folder in _folders():
            expected.update(r.cls for r in compare(load_run(folder / "linux"), load_run(folder / "qnx")))
        self.assertEqual(collections.Counter(ROW.findall(self.html)), expected)

    def test_every_qnx_only_failure_carries_its_reason(self):
        rows = re.findall(r'<tr data-class="qnx-only-fail">(.*?)</tr>', self.html, re.S)
        self.assertTrue(rows)
        for row in rows:
            self.assertIn('<span class="exc">', row)
            self.assertRegex(row, r"<p>[^<]{20,}</p>")
        self.assertNotIn('class="none"', self.html)

    def test_self_contained_and_without_durations(self):
        self.assertIsNone(EXTERNAL.search(self.html))
        self.assertIsNone(DURATION.search(self.html))
        self.assertNotRegex(self.html, r"\d+(?:\.\d+)?ms\b")

    def test_both_languages_and_a_section_per_example(self):
        for lang in htmlreport.LANGS:
            self.assertIn(f'lang="{lang}"', self.html)
            self.assertIn(htmlreport.texts()[lang]["title"], self.html)
        for folder in _folders():
            self.assertIn(f'id="suite-{folder.name}"', self.html)


class RenderTest(unittest.TestCase):
    def test_result_and_exception_text_is_escaped(self):
        page = htmlreport.to_html(_sample())
        self.assertNotIn("<img", page)
        self.assertIn("&lt;img", page)
        self.assertIn('href="https://example.org/&lt;x&gt;"', page)

    def test_unexplained_difference_is_marked_and_named_in_the_verdict(self):
        page = htmlreport.to_html(_sample(entries=[]))
        self.assertEqual(page.count('class="none"'), 3)
        self.assertIn('class="verdict bad"', page)
        self.assertEqual(collections.Counter(ROW.findall(page))["qnx-only-fail"], 2)

    def test_passing_tests_are_folded(self):
        page = htmlreport.to_html(_sample())
        folded = page.split("<details>", 1)[1]
        self.assertIn('<tr data-class="both-pass">', folded)
        self.assertNotIn('data-class="both-pass"', page.split("<details>", 1)[0])

    def test_html_is_a_report_format(self):
        self.assertIn("html", defaults()["report"]["formats"])
        self.assertTrue(RENDER["html"](_sample()).startswith("<!doctype html>"))

    def test_texts_must_cover_both_languages(self):
        with self.assertRaises(htmlreport.TextError):
            htmlreport.parse_texts('[en]\na = "x"\n')
        with self.assertRaisesRegex(htmlreport.TextError, r"\[ms\] lacks b"):
            htmlreport.parse_texts('[en]\na = "x"\nb = "y"\n[ms]\na = "x"\n')
        flat = htmlreport.texts()
        self.assertEqual(set(flat["en"]), set(flat["ms"]))
        for cls in defaults()["compare"]["classes"]:
            self.assertIn(f"class_help.{cls}", flat["en"])


class CommandLineTest(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run([sys.executable, "-m", "qnxparity", *args], cwd=ROOT, capture_output=True, text=True)

    def test_compare_format_html(self):
        proc = self._run("compare", "examples/cjson", "--format", "html")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len(ROW.findall(proc.stdout)), 22)
        self.assertIsNone(EXTERNAL.search(proc.stdout))

    def test_check_format_html_puts_every_folder_on_one_page(self):
        folders = [str(p.relative_to(ROOT)) for p in _folders()[:2]]
        proc = self._run("check", *folders, "--format", "html")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for name in folders:
            self.assertIn(f'id="suite-{pathlib.Path(name).name}"', proc.stdout)

    def test_script_check_reports_a_stale_file(self):
        module = _script()
        module.OUTPUT = ROOT / "docs" / "report" / "not-written.html"
        self.assertEqual(module.main(["--check"]), 1)


if __name__ == "__main__":
    unittest.main()
