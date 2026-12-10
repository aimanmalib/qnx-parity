"""Repository policies that keep the tool portable and publishable."""

import ast
import pathlib
import sys
import unittest

PKG = pathlib.Path(__file__).resolve().parent.parent / "qnxparity"
MAX_LINES = 300


def python_files():
    return sorted(PKG.rglob("*.py"))


class PolicyTest(unittest.TestCase):
    def test_package_imports_standard_library_only(self):
        allowed = set(sys.stdlib_module_names) | {"qnxparity", "__future__"}
        for path in python_files():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    names = [node.module or ""]
                else:
                    continue
                for name in names:
                    self.assertIn(name.split(".")[0], allowed, f"{path.name}: {name}")

    def test_files_stay_small(self):
        for path in python_files():
            n = len(path.read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(n, MAX_LINES, path.name)

    def test_no_privileged_or_rsync_calls(self):
        for path in python_files():
            text = path.read_text(encoding="utf-8")
            for word in ("sudo", "rsync"):
                self.assertNotIn(word, text, f"{path.name} mentions {word}")


if __name__ == "__main__":
    unittest.main()
