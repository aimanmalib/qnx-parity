"""End to end: run the fixture recipe locally and over the fake SSH, then compare."""

import json
import shutil

from qnxparity.config import exit_code
from tests.helpers import fixture
from tests.runhelp import RunCase, needs_tools
from tests.test_cli import run_main

RECIPE = str(fixture("recipe-c/recipe.toml"))


@needs_tools
class RunEndToEndTest(RunCase):
    def run_both(self):
        rc1, out1, err1 = run_main("run", RECIPE, "--target", "local", "--out", str(self.out))
        self.assertEqual(rc1, 0, err1)
        rc2, out2, err2 = run_main("run", RECIPE, "--target", "ssh:qnx-target", "--out", str(self.out))
        self.assertEqual(rc2, 0, err2)
        return self.out / "calc"

    def test_run_writes_the_folder_compare_reads(self):
        folder = self.run_both()
        for side in ("linux", "qnx"):
            for name in ("results/results.tap", "fingerprint.txt", "run.json", "log.txt"):
                self.assertTrue((folder / side / name).is_file(), f"{side}/{name}")
        meta = json.loads((folder / "qnx" / "run.json").read_text())
        self.assertEqual((meta["recipe"], meta["target"], meta["test_exit"]), ("calc", "ssh", 0))
        fp = (folder / "qnx" / "fingerprint.txt").read_text()
        self.assertIn("qnx-target", fp)
        self.assertNotIn(shutil.os.uname().nodename, fp)
        self.assertIn("linux-host", (folder / "linux" / "fingerprint.txt").read_text())

    def test_compare_flags_the_qnx_only_failure_then_an_exception_clears_it(self):
        folder = self.run_both()
        rc, out, _ = run_main("compare", str(folder))
        self.assertEqual(rc, exit_code("unexplained"))
        self.assertIn("divide", out)
        (folder / "exceptions.toml").write_text(
            '[[exception]]\nmatch = "divide"\nclass = "port-gap"\n'
            'reason = "Stand-in for a QNX-only failure in the fixture suite."\n', encoding="utf-8")
        rc, out, _ = run_main("check", str(folder))
        self.assertEqual(rc, exit_code("ok"), out)

    def test_same_environment_on_both_sides_compares_clean(self):
        import os
        os.environ["FAKESSH_ENV"] = ""
        folder = self.run_both()
        rc, out, _ = run_main("compare", str(folder))
        self.assertEqual(rc, exit_code("ok"), out)

    def test_ssh_side_sets_path_and_stays_in_its_workdir(self):
        self.run_both()
        sent = self.sshlog.read_text()
        self.assertIn("PATH=/usr/bin:/bin:/proc/boot:/system/bin; export PATH", sent)
        self.assertIn("nice -n 10", sent)
        self.assertNotIn("rm -rf /", sent.replace('rm -rf "$HOME"/', ""))
        self.assertTrue((self.home / "qnx-parity" / "calc" / "src" / "check_calc").is_file())
        self.assertEqual(sorted(p.name for p in self.home.iterdir()), ["qnx-parity"])

    def test_no_durations_are_written(self):
        folder = self.run_both()
        for path in folder.rglob("*"):
            if path.is_file():
                text = path.read_text(errors="replace")
                self.assertNotRegex(text, r"\d+(\.\d+)? ?(ms|sec|µs|ns)\b", str(path))
