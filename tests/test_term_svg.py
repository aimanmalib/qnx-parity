import contextlib
import importlib.util
import io
import pathlib
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "term_svg.py"
spec = importlib.util.spec_from_file_location("term_svg", SCRIPT)
term_svg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(term_svg)


class TermSvgTest(unittest.TestCase):
    def test_render_escapes_markup_and_keeps_indentation(self):
        svg = term_svg.render("t <x>", "cmd", ["  <command> & more"])
        self.assertIn("&lt;command&gt;", svg)
        self.assertIn("&amp;", svg)
        self.assertIn("  &lt;command", svg)
        self.assertNotIn("<x>", svg)

    def test_exit_lines_and_comments_are_coloured(self):
        t = term_svg.THEME
        self.assertEqual(term_svg.colour("[exit 0]", t), t["ok"])
        self.assertEqual(term_svg.colour("[exit 1]", t), t["bad"])
        self.assertEqual(term_svg.colour("# a note", t), t["dim"])
        self.assertEqual(term_svg.colour("$ qnx-parity check x", t), t["prompt"])

    def test_capture_drops_durations(self):
        code = "print('Ran 3 tests in 0.512s'); print('x in 12s')"
        lines = term_svg.capture([sys.executable, "-c", code], tail=0)
        self.assertEqual(lines, ["Ran 3 tests", "x"])

    def test_capture_strip_and_tail(self):
        code = "print('a (tests.m.C.a) ok'); print('b (tests.m.C.b) ok')"
        lines = term_svg.capture([sys.executable, "-c", code], tail=1, strip=[r" \(tests\.[^)]*\)"])
        self.assertEqual(lines, ["b ok"])

    def test_main_writes_svg_and_requires_command(self):
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d) / "o.svg"
            rc = term_svg.main([str(out), "--show", "demo", "--", sys.executable, "-c", "print(1)"])
            self.assertEqual(rc, 0)
            self.assertTrue(out.read_text(encoding="utf-8").startswith("<svg"))
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                term_svg.main([str(out)])


if __name__ == "__main__":
    unittest.main()
