import tempfile
import unittest
from pathlib import Path

from qnxparity.compare import RunError, classify, compare, load_run, needs_reason
from qnxparity.config import defaults
from tests.helpers import fixture, write_run


class ClassifyTest(unittest.TestCase):
    def test_every_class(self):
        cases = {
            ("pass", "pass"): "both-pass",
            ("skip", "pass"): "both-pass",
            ("fail", "error"): "both-fail",
            ("pass", "fail"): "qnx-only-fail",
            ("skip", "error"): "qnx-only-fail",
            ("fail", "pass"): "qnx-only-pass",
            ("pass", None): "missing-on-qnx",
            (None, "fail"): "missing-on-linux",
        }
        for (lo, qo), cls in cases.items():
            self.assertEqual(classify(lo, qo), cls, (lo, qo))
        self.assertEqual(set(cases.values()), set(defaults()["compare"]["classes"]))


class CompareTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp))

    def test_rows_cover_both_sides_sorted(self):
        linux = load_run(write_run(self.tmp / "l", {"b": "pass", "a": "pass", "c": "fail", "d": "pass"}))
        qnx = load_run(write_run(self.tmp / "q", {"a": "pass", "b": "fail", "c": "fail", "e": "pass"}))
        rows = compare(linux, qnx)
        self.assertEqual([r.id for r in rows], ["a", "b", "c", "d", "e"])
        self.assertEqual([r.cls for r in rows],
                         ["both-pass", "qnx-only-fail", "both-fail", "missing-on-qnx", "missing-on-linux"])
        b = rows[1]
        self.assertEqual((b.linux, b.qnx), ("pass", "fail"))
        self.assertIn("fail in b", b.detail)
        self.assertEqual([r.id for r in rows if needs_reason(r)], ["b", "d"])

    def test_run_folder_metadata_and_fingerprint(self):
        folder = write_run(self.tmp / "q", {"a": "pass"}, fingerprint="QNX qnx-target 8.0.0 x86_64\nboot 1",
                           meta={"recipe": "demo", "rev": "abc123"})
        run = load_run(folder)
        self.assertTrue(run.fingerprint.startswith("QNX qnx-target 8.0.0"))
        self.assertEqual(run.meta["recipe"], "demo")

    def test_result_files_directly_in_folder(self):
        folder = self.tmp / "flat"
        folder.mkdir()
        (folder / "x.tap").write_text(fixture("perl-tap13.tap").read_text())
        (folder / "notes.txt").write_text("not a result file")
        self.assertTrue(load_run(folder).results)

    def test_several_files_merge_to_the_worst_outcome(self):
        folder = write_run(self.tmp / "q", {"a": "pass", "b": "pass"})
        write_run(folder, {"a": "error"}, name="again.xml")
        self.assertEqual(load_run(folder).results["a"].outcome, "error")

    def test_empty_or_missing_folder_is_a_named_error(self):
        (self.tmp / "empty").mkdir()
        for path in (self.tmp / "empty", self.tmp / "nope"):
            with self.assertRaises(RunError) as ctx:
                load_run(path)
            self.assertIn(str(path), str(ctx.exception))

    def test_bad_metadata_is_a_named_error(self):
        folder = write_run(self.tmp / "q", {"a": "pass"})
        (folder / "run.json").write_text("[1, 2]")
        with self.assertRaises(RunError):
            load_run(folder)

    def test_real_fixture_against_itself_has_no_difference(self):
        for side in ("l", "q"):
            (self.tmp / side).mkdir()
            (self.tmp / side / "pytest.xml").write_text(fixture("pytest-xunit2.xml").read_text())
        rows = compare(load_run(self.tmp / "l"), load_run(self.tmp / "q"))
        self.assertTrue(rows)
        self.assertFalse([r for r in rows if needs_reason(r)])


if __name__ == "__main__":
    unittest.main()
