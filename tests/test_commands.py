import json
import shutil
import tempfile
import unittest
from pathlib import Path

from qnxparity.config import exit_code
from tests.helpers import write_run
from tests.test_cli import run_main

REASON = "The test reads a Linux-only interface; the code under test does not use it."


class CommandsTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        meta = {"recipe": "demo", "rev": "0123abc"}
        write_run(self.dir / "linux", {"a": "pass", "b": "pass", "c": "fail", "d": "pass"},
                  "Linux host 6.8.0 x86_64", meta)
        write_run(self.dir / "qnx", {"a": "pass", "b": "fail", "c": "fail"},
                  "QNX qnx-target 8.0.0 x86pc x86_64", meta)
        self.exc = self.dir / "exceptions.toml"

    def fill(self, text, reason=REASON, cls="platform-difference"):
        text = text.replace('class = ""', f'class = "{cls}"', 1).replace('reason = ""', f'reason = "{reason}"', 1)
        return text

    def test_draft_then_check_until_every_reason_is_filled(self):
        rc, out, _ = run_main("check", str(self.dir))
        self.assertEqual(rc, exit_code("unexplained"))
        self.assertIn("no reason: b (qnx-only-fail, linux=pass, qnx=fail)", out)
        self.assertIn("no reason: d (missing-on-qnx, linux=pass, qnx=missing)", out)

        rc, _, err = run_main("explain", str(self.dir), "--draft")
        self.assertEqual(rc, exit_code("unexplained"))
        self.assertIn("drafted 2 entries", err)
        drafted = self.exc.read_text()
        self.assertEqual(drafted.count("[[exception]]"), 2)

        # Drafting again adds nothing; the drafted entries still fail the check.
        run_main("explain", str(self.dir), "--draft")
        self.assertEqual(self.exc.read_text(), drafted)
        rc, out, _ = run_main("check", str(self.dir))
        self.assertEqual(rc, exit_code("unexplained"))
        self.assertIn("incomplete: line", out)

        one = self.fill(drafted)
        self.exc.write_text(one)
        self.assertEqual(run_main("check", str(self.dir))[0], exit_code("unexplained"))
        self.exc.write_text(self.fill(one, cls="port-gap", reason="The test needs fork-server support not ported yet."))
        rc, out, _ = run_main("check", str(self.dir))
        self.assertEqual(rc, exit_code("ok"), out)
        self.assertIn("no unexplained difference", out)

    def test_short_reason_still_fails(self):
        run_main("explain", str(self.dir), "--draft")
        text = self.exc.read_text()
        self.exc.write_text(self.fill(self.fill(text), reason="flaky"))
        rc, out, _ = run_main("check", str(self.dir))
        self.assertEqual(rc, exit_code("unexplained"))
        self.assertIn("shorter than 20", out)

    def test_stale_exception_fails_only_with_strict(self):
        self.exc.write_text(
            f'[[exception]]\nmatch = "*"\nclass = "environment"\nreason = "{REASON}"\n\n'
            f'[[exception]]\nmatch = "removed::test"\nclass = "port-gap"\nreason = "{REASON}"\n')
        self.assertEqual(run_main("check", str(self.dir))[0], exit_code("ok"))
        rc, out, _ = run_main("check", str(self.dir), "--strict")
        self.assertEqual(rc, exit_code("stale"))
        self.assertIn("stale: line 6: removed::test", out)

    def test_compare_formats_and_output_file(self):
        rc, out, _ = run_main("compare", str(self.dir))
        self.assertEqual(rc, exit_code("unexplained"))
        self.assertIn("# Parity report: demo", out)
        target = self.dir / "report.json"
        rc, out, err = run_main("compare", "--linux", str(self.dir / "linux"), "--qnx", str(self.dir / "qnx"),
                                "--format", "json", "--output", str(target))
        self.assertEqual(out, "")
        self.assertIn("result:", err)
        self.assertEqual(json.loads(target.read_text())["counts"]["missing-on-qnx"], 1)
        rc, out, _ = run_main("check", str(self.dir), "--format", "junit")
        self.assertTrue(out.startswith("<?xml"))

    def test_invalid_exceptions_file_is_an_error_with_line(self):
        self.exc.write_text('\n[[exception]]\nmatch = "b"\nclass = "bug"\nreason = "x"\n')
        rc, _, err = run_main("check", str(self.dir))
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("exceptions.toml:2", err)

    def test_missing_run_and_missing_paths(self):
        shutil.rmtree(self.dir / "qnx")
        rc, _, err = run_main("compare", str(self.dir))
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("qnx", err)
        rc, _, _ = run_main("compare", "--linux", str(self.dir / "linux"))
        self.assertEqual(rc, exit_code("usage"))


if __name__ == "__main__":
    unittest.main()
