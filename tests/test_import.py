"""``qnx-parity import``: results from another harness become a run folder that compare/check read."""

import contextlib
import io
import json
import pathlib
import tempfile
import unittest

from qnxparity import cli
from qnxparity.config import exit_code

QNX_FP = "upstream v4.3.2\nQNX labbox 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64\nPython 3.14.0\n"
LINUX_FP = "Linux buildhost 6.8.0 #1 SMP x86_64 GNU/Linux\n"


def junit(cases: dict, suite: str = "core") -> str:
    tags = {"fail": '<failure message="boom"/>', "error": '<error message="bad"/>', "skip": "<skipped/>"}
    body = "".join(f'<testcase classname="{suite}" name="{n}" time="1.234">{tags.get(o, "")}</testcase>'
                   for n, o in cases.items())
    return (f'<?xml version="1.0"?><testsuites><testsuite name="{suite}" time="206.671" '
            f'timestamp="2026-12-11T04:39:00" hostname="labbox">{body}</testsuite></testsuites>\n')


def run_main(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = cli.main([str(a) for a in argv])
        except SystemExit as exc:
            rc = exc.code
    return rc, out.getvalue(), err.getvalue()


class ImportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        self.example = self.dir / "example"

    def write(self, name: str, text: str) -> pathlib.Path:
        path = self.dir / "in" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def imp(self, side: str, files, fp: str, *extra):
        return run_main("import", self.example, *files, "--side", side, "--format", "junit",
                        "--fingerprint", self.write(f"{side}-fp.txt", fp), *extra)

    def test_durations_timestamps_and_host_names_are_removed(self):
        rc, _, err = self.imp("qnx", [self.write("t2-core.xml", junit({"a": "pass"}))], QNX_FP)
        self.assertEqual(rc, exit_code("ok"), err)
        text = (self.example / "qnx/results/t2-core.xml").read_text()
        self.assertNotIn("1.234", text)
        self.assertNotIn("206.671", text)
        self.assertNotIn("2026-12-11T04:39", text)
        self.assertNotIn("labbox", text)
        self.assertIn('time="0"', text)

    def test_fingerprint_without_uname_line_is_rejected(self):
        rc, _, err = self.imp("qnx", [self.write("s.xml", junit({"a": "pass"}))], "Python 3.14.0\n")
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("uname", err)
        self.assertFalse((self.example / "qnx").exists())

    def test_fingerprint_puts_uname_first_and_hides_the_machine_name(self):
        self.imp("qnx", [self.write("s.xml", junit({"a": "pass"}))], QNX_FP)
        lines = (self.example / "qnx/fingerprint.txt").read_text().splitlines()
        self.assertEqual(lines[0], "QNX qnx-target 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64")
        self.assertIn("upstream v4.3.2", lines)
        self.assertNotIn("labbox", "\n".join(lines))

    def test_wrong_format_is_rejected_and_leaves_no_folder(self):
        tap = self.write("suite.xml", "TAP version 13\n1..1\nok 1 - a\n")
        rc, _, err = self.imp("qnx", [tap], QNX_FP)
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("suite.xml read as junit (line 1): not well-formed XML", err)
        self.assertFalse((self.example / "qnx").exists())
        self.assertEqual(list(self.example.iterdir()), [])

    def test_two_suite_files_are_both_read_and_recorded(self):
        files = [self.write("t2-core.xml", junit({"a": "pass"}, "core")),
                 self.write("t2-plugins.xml", junit({"b": "fail"}, "plugins"))]
        rc, _, _ = self.imp("qnx", files, QNX_FP, "--recipe", "demo", "--rev", "abc", "--source", "port run")
        self.assertEqual(rc, exit_code("ok"))
        meta = json.loads((self.example / "qnx/run.json").read_text())
        self.assertEqual(meta["files"], ["t2-core.xml", "t2-plugins.xml"])
        self.assertTrue(meta["imported"])
        self.assertEqual((meta["recipe"], meta["rev"], meta["source"], meta["target"]),
                         ("demo", "abc", "port run", "ssh"))

    def test_junit_read_as_tap_is_rejected(self):
        rc, _, err = run_main("import", self.example, self.write("s.xml", junit({"a": "pass"})), "--side", "qnx",
                              "--format", "tap", "--fingerprint", self.write("fp", QNX_FP))
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("s.xml read as tap", err)
        self.assertNotIn(".partial", err)

    def test_tap_timing_lines_are_removed(self):
        tap = self.write("s.tap", "TAP version 13\n1..1\nok 1 - a\n  ---\n  duration_ms: 812.5\n  ...\n# time=3.2s\n")
        rc, _, err = run_main("import", self.example, tap, "--side", "linux", "--format", "tap",
                              "--fingerprint", self.write("fp", LINUX_FP))
        self.assertEqual(rc, exit_code("ok"), err)
        text = (self.example / "linux/results/s.tap").read_text()
        self.assertNotIn("812", text)
        self.assertNotIn("3.2", text)

    def test_same_file_name_twice_is_rejected(self):
        a = self.write("s.xml", junit({"a": "pass"}))
        rc, _, err = self.imp("qnx", [a, a], QNX_FP)
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("s.xml", err)

    def test_existing_run_folder_needs_force(self):
        first = self.write("s.xml", junit({"a": "pass"}))
        self.assertEqual(self.imp("qnx", [first], QNX_FP)[0], exit_code("ok"))
        second = self.write("s2.xml", junit({"b": "pass"}))
        rc, _, err = self.imp("qnx", [second], QNX_FP)
        self.assertEqual(rc, exit_code("usage"))
        self.assertIn("--force", err)
        self.assertTrue((self.example / "qnx/results/s.xml").exists())
        self.assertEqual(self.imp("qnx", [second], QNX_FP, "--force")[0], exit_code("ok"))
        self.assertEqual(sorted(p.name for p in (self.example / "qnx/results").iterdir()), ["s2.xml"])

    def test_strip_removes_absolute_path_prefixes(self):
        xml = junit({"a": "pass"}).replace('name="a"', 'name="a" file="/data/home/u/work/tests/test_a.py"')
        self.imp("qnx", [self.write("s.xml", xml)], QNX_FP, "--strip", "/data/home/u/work/")
        text = (self.example / "qnx/results/s.xml").read_text()
        self.assertIn('file="tests/test_a.py"', text)

    def test_compare_and_check_read_imported_folders(self):
        self.imp("linux", [self.write("l.xml", junit({"a": "pass", "b": "pass"}))], LINUX_FP)
        self.imp("qnx", [self.write("q.xml", junit({"a": "pass", "b": "fail"}))], QNX_FP)
        self.assertEqual(run_main("check", self.example)[0], exit_code("unexplained"))
        (self.example / "exceptions.toml").write_text(
            '[[exception]]\nmatch = "core::b"\nclass = "platform-difference"\n'
            'reason = "the platform does not provide the call this test needs"\n', encoding="utf-8")
        rc, out, err = run_main("check", self.example, "--strict")
        self.assertEqual(rc, exit_code("ok"), out + err)
        rc, out, _ = run_main("compare", self.example)
        self.assertIn("QNX qnx-target 8.0.0", out)
        self.assertIn("Linux linux-host 6.8.0", out)

    def test_missing_input_file_is_a_usage_error(self):
        rc, _, err = run_main("import", self.example, self.dir / "nope.xml", "--side", "qnx",
                              "--format", "junit", "--fingerprint", self.write("fp", QNX_FP))
        self.assertEqual(rc, exit_code("usage"))
        self.assertIn("nope.xml", err)


if __name__ == "__main__":
    unittest.main()
