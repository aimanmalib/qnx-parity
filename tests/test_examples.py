"""Committed example results: real runs on QNX 8.0 and Linux that the tool must keep accepting."""

import importlib.util
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
DURATION = re.compile(r'\btime="(?!0(?:\.0+)?")[^"]*"|\b\d+(?:\.\d+)? ?(?:ms|µs|us|ns)\b')
PRIVATE = re.compile(r"/home/(?!qnxuser\b)|wsl|makmal")


def example_folders():
    return sorted(p for p in EXAMPLES.iterdir() if (p / "qnx").is_dir() and (p / "linux").is_dir())


class ExamplesTest(unittest.TestCase):
    def test_there_is_at_least_one_example(self):
        self.assertTrue(example_folders(), "examples/ holds no linux/ + qnx/ pair")

    def test_every_example_passes_strict_check(self):
        for folder in example_folders():
            with self.subTest(example=folder.name):
                proc = subprocess.run(
                    [sys.executable, "-m", "qnxparity", "check", str(folder), "--strict"],
                    cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_qnx_fingerprint_is_qnx_8(self):
        for folder in example_folders():
            with self.subTest(example=folder.name):
                first = (folder / "qnx" / "fingerprint.txt").read_text().splitlines()[0]
                self.assertTrue(first.startswith("QNX "), first)
                self.assertIn(" 8.0.0 ", first)
                self.assertIn("qnx-target", first)

    def test_no_durations_or_private_names(self):
        for path in sorted(EXAMPLES.rglob("*")):
            if path.is_file():
                with self.subTest(file=str(path.relative_to(ROOT))):
                    text = path.read_text(errors="replace")
                    self.assertIsNone(DURATION.search(text))
                    self.assertIsNone(PRIVATE.search(text))

    def test_no_absolute_source_paths_or_host_names_in_results(self):
        for path in sorted(EXAMPLES.rglob("results/**/*")):
            if path.is_file():
                name = path.relative_to(EXAMPLES).parts[0]
                with self.subTest(file=str(path.relative_to(ROOT))):
                    text = path.read_text(errors="replace")
                    self.assertNotIn(f"/{name}/src/", text)
                    self.assertNotRegex(text, r'hostname="(?!target")')

    def test_readme_table_matches_results(self):
        spec = importlib.util.spec_from_file_location("examples_table", ROOT / "scripts" / "examples_table.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for readme, prefix in mod.READMES.items():
            with self.subTest(readme=str(readme.relative_to(ROOT))):
                self.assertEqual(mod.current(readme), mod.table(prefix),
                                 f"{readme.relative_to(ROOT)} is out of date: python3 scripts/examples_table.py --write")


if __name__ == "__main__":
    unittest.main()
