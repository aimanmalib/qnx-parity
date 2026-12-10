import contextlib
import io
import subprocess
import sys
import unittest

from qnxparity import __version__, cli, commands
from qnxparity.config import exit_code


def run_main(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = cli.main(list(argv))
        except SystemExit as exc:
            rc = exc.code
    return rc, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def test_every_command_is_registered(self):
        rc, out, _ = run_main("--help")
        self.assertEqual(rc, 0)
        for name in ("run", "compare", "explain", "check"):
            self.assertIn(name, out)

    def test_unimplemented_command_returns_error_code(self):
        for name in set(cli.COMMANDS) - set(commands.HANDLED):
            rc, _, err = run_main(name)
            self.assertEqual(rc, exit_code("error"), name)
            self.assertIn("not implemented", err)

    def test_comparison_commands_without_paths_are_usage_errors(self):
        for name in commands.HANDLED:
            rc, _, err = run_main(name)
            self.assertEqual(rc, exit_code("usage"), name)
            self.assertIn("--linux", err)

    def test_missing_command_uses_usage_code_not_a_result_code(self):
        rc, _, err = run_main()
        self.assertEqual(rc, exit_code("usage"))
        self.assertNotIn(rc, (exit_code("ok"), exit_code("unexplained"), exit_code("stale")))
        self.assertIn("error", err)

    def test_unknown_command_uses_usage_code(self):
        rc, _, _ = run_main("frobnicate")
        self.assertEqual(rc, exit_code("usage"))

    def test_version(self):
        rc, out, _ = run_main("--version")
        self.assertEqual(rc, 0)
        self.assertIn(__version__, out)

    def test_module_entry_point(self):
        proc = subprocess.run(
            [sys.executable, "-m", "qnxparity", "--version"],
            capture_output=True, text=True, check=False, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(__version__, proc.stdout)


if __name__ == "__main__":
    unittest.main()
