"""``check`` as the CI gate: several committed folders, one exit code, one JUnit file."""

import json
import re
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from qnxparity.config import exit_code
from tests.helpers import write_run
from tests.test_cli import run_main

ROOT = Path(__file__).resolve().parent.parent
REASON = "The test reads a Linux-only interface; the code under test does not use it."


def committed_examples():
    return sorted(p for p in (ROOT / "examples").iterdir() if (p / "qnx").is_dir() and (p / "linux").is_dir())


class CheckExamplesTest(unittest.TestCase):
    """Copies of the committed examples: the real gate passes, and fails once a reason is removed."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        self.folders = []
        for src in committed_examples():
            shutil.copytree(src, self.dir / src.name)
            self.folders.append(str(self.dir / src.name))

    def explained_example(self):
        """A copied example whose exceptions file explains at least one difference."""
        for folder in map(Path, self.folders):
            if "[[exception]]" in (folder / "exceptions.toml").read_text():
                return folder
        self.skipTest("no committed example has an exception")

    def test_all_committed_examples_pass_strict_in_one_call(self):
        rc, out, _ = run_main("check", *self.folders, "--strict")
        self.assertEqual(rc, exit_code("ok"), out)
        self.assertIn(f"checked {len(self.folders)} folders, 0 not clean", out)

    def test_removing_one_reason_fails_the_gate(self):
        folder = self.explained_example()
        exc = folder / "exceptions.toml"
        text = exc.read_text()
        mutant = re.sub(r'reason = """.*?"""|reason = "[^"]*"', 'reason = ""', text, count=1, flags=re.S)
        self.assertNotEqual(mutant, text)
        exc.write_text(mutant)
        rc, out, _ = run_main("check", *self.folders, "--strict")
        self.assertEqual(rc, exit_code("unexplained"), out)
        self.assertIn("incomplete: line", out)
        self.assertIn("1 not clean", out)

    def test_junit_names_the_unexplained_test(self):
        folder = self.explained_example()
        (folder / "exceptions.toml").write_text("")
        target = self.dir / "parity.xml"
        rc, out, err = run_main("check", *self.folders, "--strict", "--format", "junit", "--output", str(target))
        self.assertEqual(rc, exit_code("unexplained"))
        self.assertEqual(out, "")
        self.assertIn("result: exit 1", err)
        root = ET.parse(target).getroot()
        self.assertEqual(root.tag, "testsuites")
        self.assertEqual([s.get("name") for s in root], [Path(f).name for f in self.folders])
        failed = [c for c in root.iter("testcase") if c.find("failure") is not None]
        self.assertTrue(failed)
        self.assertEqual({c.get("classname") for c in failed}, {folder.name})
        self.assertEqual(root.get("failures"), str(len(failed)))
        self.assertNotIn("time=", target.read_text())


class CheckFoldersTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)

    def folder(self, name, qnx, exceptions="", fingerprint=True):
        base = self.dir / name
        meta = {"recipe": name, "rev": "0123abc"}
        write_run(base / "linux", {"a": "pass", "b": "pass"}, "Linux host 6.8.0 x86_64" if fingerprint else "", meta)
        write_run(base / "qnx", qnx, "QNX qnx-target 8.0.0 x86pc x86_64" if fingerprint else "", meta)
        (base / "exceptions.toml").write_text(exceptions)
        return str(base)

    def test_exit_code_is_the_worst_by_configured_order(self):
        clean = self.folder("clean", {"a": "pass", "b": "pass"})
        stale = self.folder("stale", {"a": "pass", "b": "pass"},
                            f'[[exception]]\nmatch = "gone"\nclass = "port-gap"\nreason = "{REASON}"\n')
        broken = self.folder("broken", {"a": "pass", "b": "fail"})
        self.assertEqual(run_main("check", clean, stale)[0], exit_code("ok"))
        self.assertEqual(run_main("check", clean, stale, "--strict")[0], exit_code("stale"))
        self.assertEqual(run_main("check", stale, broken, "--strict")[0], exit_code("unexplained"))
        shutil.rmtree(Path(clean) / "qnx")
        rc, out, err = run_main("check", clean, broken)
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("clean: error:", out)
        self.assertIn("qnx", err)

    def test_missing_fingerprint_is_an_error(self):
        folder = self.folder("nofp", {"a": "pass", "b": "pass"}, fingerprint=False)
        rc, out, err = run_main("check", folder)
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("no fingerprint.txt", err)
        rc, out, _ = run_main("check", folder, "--format", "junit")
        root = ET.fromstring(out.split("\n", 1)[1])
        self.assertEqual(root.get("errors"), "1")
        self.assertIsNotNone(root.find("./testsuite/testcase/error"))
        # compare stays usable on runs without one: it is a report, not the gate.
        self.assertEqual(run_main("compare", folder)[0], exit_code("ok"))

    def test_json_lists_every_folder(self):
        a = self.folder("one", {"a": "pass", "b": "pass"})
        b = self.folder("two", {"a": "pass", "b": "fail"})
        rc, out, _ = run_main("check", a, b, "--format", "json")
        data = json.loads(out)
        self.assertEqual(rc, data["exit"])
        self.assertEqual(data["exit"], exit_code("unexplained"))
        self.assertEqual([f["recipe"] for f in data["folders"]], ["one", "two"])
        self.assertEqual(data["folders"][1]["unexplained"], ["b"])

    def test_single_folder_output_is_unchanged(self):
        folder = self.folder("solo", {"a": "pass", "b": "pass"})
        rc, out, _ = run_main("check", folder, "--format", "junit")
        self.assertEqual(rc, exit_code("ok"))
        root = ET.fromstring(out.split("\n", 1)[1])
        self.assertEqual((root.tag, root.get("name")), ("testsuite", "qnx-parity"))
        self.assertNotIn("checked", run_main("check", folder)[1])

    def test_single_run_options_need_a_single_folder(self):
        a = self.folder("one", {"a": "pass", "b": "pass"})
        rc, _, err = run_main("check", a, a, "--linux", a)
        self.assertEqual(rc, exit_code("usage"))
        self.assertIn("single folder", err)
        self.assertEqual(run_main("check")[0], exit_code("usage"))


class WorkflowTest(unittest.TestCase):
    def test_ci_runs_the_gate_on_committed_examples(self):
        text = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
        try:
            import yaml
        except ImportError:
            yaml = None
        if yaml is not None:
            doc = yaml.safe_load(text)
            steps = [s for job in doc["jobs"].values() for s in job["steps"]]
            runs = " ".join(s.get("run", "") for s in steps)
        else:
            self.assertIn("jobs:", text)
            runs = text
        self.assertRegex(runs, r"qnxparity check examples/\*/ --strict --format junit --output \S+")
        self.assertNotRegex(text.lower(), r"\bqnx sdp\b|qcc|ssh ")

    def test_ci_can_be_run_by_hand(self):
        text = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
        self.assertRegex(text, r"(?m)^  workflow_dispatch:")

    def test_pages_publishes_only_the_committed_report(self):
        text = (ROOT / ".github" / "workflows" / "pages.yml").read_text()
        self.assertIn("if: ${{ !github.event.repository.private }}", text)
        self.assertNotIn("secrets.", text)
        self.assertNotRegex(text.lower(), r"\bqnx sdp\b|qcc|ssh ")
        copies = re.findall(r"cp (\S+) _site/(\S+)", text)
        self.assertEqual(sorted(copies), [("docs/report/parity-report.html", "index.html"),
                                          ("docs/report/parity-report.html", "parity-report.html")])
        self.assertTrue((ROOT / "docs" / "report" / "parity-report.html").is_file())
        self.assertRegex(text, r"path: _site\n")
        url = "https://aimanmalib.github.io/qnx-parity/parity-report.html"
        for doc in ("README.md", "docs/hantar/HANTAR.md"):
            self.assertIn(url, (ROOT / doc).read_text(encoding="utf-8"), doc)


if __name__ == "__main__":
    unittest.main()
