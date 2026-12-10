"""A run that cannot be trusted stops with a named error and leaves the previous results alone."""

import time

from qnxparity.config import exit_code
from tests.helpers import fixture
from tests.runhelp import RunCase, needs_tools
from tests.test_cli import run_main

SRC = fixture("recipe-c/src")


def recipe(steps='["make check_calc"]', test='"make check"', extra=""):
    return (f'name = "calc"\n[source]\npath = "{SRC}"\n[build]\nsteps = {steps}\n'
            f'[test]\ncommand = {test}\nresults = ["*.tap"]\n{extra}')


@needs_tools
class RunFailureTest(RunCase):
    def run_ssh(self, text, *extra):
        path = self.write("r.toml", text)
        return run_main("run", str(path), "--target", "ssh:qnx-target", "--out", str(self.out), *extra)

    def test_reboot_mid_run_invalidates_it(self):
        (self.home / "boot_id").write_text("boot-1\n")
        with self.fingerprint_commands(["uname -a", 'cat "$HOME/boot_id"']):
            rc, _, err = self.run_ssh(recipe(steps='["make check_calc", "echo boot-2 > \\"$HOME/boot_id\\""]'))
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("RunInvalid", err)
        self.assertFalse((self.out / "calc" / "qnx").exists())
        self.assertIn("RunInvalid", (self.out / "calc" / "qnx.failed.log").read_text())

    def test_step_limit_stops_the_step(self):
        start = time.monotonic()
        rc, _, err = self.run_ssh(recipe(steps='["sleep 30"]', extra="[target]\ntimeout_s = 1\n"))
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("StepTimeout", err)
        self.assertLess(time.monotonic() - start, 20)

    def test_failed_build_keeps_the_previous_run(self):
        rc, _, err = self.run_ssh(recipe())
        self.assertEqual(rc, 0, err)
        rc, _, err = self.run_ssh(recipe(steps='["make no-such-target"]'))
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("BuildFailed", err)
        self.assertTrue((self.out / "calc" / "qnx" / "results" / "results.tap").is_file())
        self.assertTrue((self.out / "calc" / "qnx.failed.log").is_file())
        rc, _, err = self.run_ssh(recipe())
        self.assertEqual(rc, 0, err)
        self.assertFalse((self.out / "calc" / "qnx.failed.log").exists())

    def test_failing_tests_are_results_not_errors(self):
        rc, out, err = self.run_ssh(recipe(test='"make check; exit 1"'))
        self.assertEqual(rc, 0, err)
        self.assertIn("exit status 1", out)

    def test_no_matching_result_file(self):
        rc, _, err = self.run_ssh(recipe(test='"true"'))
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("NoResults", err)

    def test_missing_target_command_is_named(self):
        rc, _, err = self.run_ssh(recipe(extra='[target]\nneeds = ["make", "no-such-tool-xyz"]\n'))
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("no-such-tool-xyz", err)
        self.assertNotIn("make,", err)

    def test_unreachable_host(self):
        path = self.write("r.toml", recipe())
        rc, _, err = run_main("run", str(path), "--target", "ssh:unreachable", "--out", str(self.out))
        self.assertEqual(rc, exit_code("error"))
        self.assertIn("cannot reach unreachable", err)


class RunUsageTest(RunCase):
    def test_bad_target_and_bad_recipe_are_usage_errors(self):
        good = str(fixture("recipe-c/recipe.toml"))
        for argv in (("run", good, "--target", "serial:x"), ("run", good, "--target", "ssh:-oProxyCommand=x"),
                     ("run", str(self.write("bad.toml", "[source]\n")), "--target", "local"),
                     ("run", good)):
            rc, _, err = run_main(*argv)
            self.assertEqual(rc, exit_code("usage"), argv)
