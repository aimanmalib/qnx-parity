"""The explain-loop demo used by the README and the tutorial runs on committed results and ends clean."""

import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "demo-explain.sh"


class DemoExplainTest(unittest.TestCase):
    def test_loop_goes_from_unexplained_to_clean(self):
        proc = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True, timeout=120, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        exits = [ln for ln in proc.stdout.splitlines() if ln.startswith("[exit ")]
        self.assertEqual(exits, ["[exit 1]", "[exit 1]", "[exit 0]"])
        self.assertIn('reason = ""', proc.stdout)
        self.assertIn("no unexplained difference", proc.stdout)

    def test_repository_examples_are_untouched(self):
        before = (ROOT / "examples" / "cjson" / "exceptions.toml").read_bytes()
        subprocess.run(["bash", str(SCRIPT)], capture_output=True, timeout=120, check=False)
        self.assertEqual((ROOT / "examples" / "cjson" / "exceptions.toml").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
