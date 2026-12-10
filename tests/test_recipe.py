import pathlib
import tempfile
import unittest

from qnxparity.recipe import RecipeError, load, parse
from tests.helpers import fixture

SHA = "0123456789abcdef0123456789abcdef01234567"
GOOD = f"""
name = "demo"
[source]
git = "https://example.org/demo.git"
rev = "{SHA}"
[build]
steps = ["make"]
[test]
command = "make check"
results = ["build/*.xml"]
format = "junit"
[env]
CFLAGS = "-O1"
[target]
needs = ["make"]
timeout_s = 60
"""


class RecipeTest(unittest.TestCase):
    def test_full_recipe(self):
        r = parse(GOOD, "recipes/demo.toml")
        self.assertEqual((r.name, r.git, r.rev, r.format), ("demo", "https://example.org/demo.git", SHA, "junit"))
        self.assertEqual(r.steps, ("make",))
        self.assertEqual(r.results, ("build/*.xml",))
        self.assertEqual(r.env, {"CFLAGS": "-O1"})
        self.assertEqual((r.needs, r.timeout_s), (("make",), 60))

    def test_fixture_recipe_with_local_source(self):
        r = load(fixture("recipe-c/recipe.toml"))
        self.assertEqual(r.name, "calc")
        self.assertTrue((r.source_path / "Makefile").is_file())

    def test_name_defaults_to_file_name(self):
        r = parse(GOOD.replace('name = "demo"', ""), "recipes/zlib.toml")
        self.assertEqual(r.name, "zlib")

    def assertRejected(self, text, *words):
        with self.assertRaises(RecipeError) as ctx:
            parse(text, "r.toml")
        for word in words:
            self.assertIn(word, str(ctx.exception))
        self.assertTrue(str(ctx.exception).startswith("r.toml: "))

    def test_rev_must_be_a_full_commit_sha(self):
        self.assertRejected(GOOD.replace(SHA, "v1.7.18"), "40-character")
        self.assertRejected(GOOD.replace(SHA, SHA[:12]), "40-character")

    def test_schema_errors_are_named(self):
        self.assertRejected(GOOD.replace("[env]", "[envv]"), "envv")
        self.assertRejected(GOOD.replace('format = "junit"', 'format = "csv"'), "format")
        self.assertRejected(GOOD.replace('results = ["build/*.xml"]', "results = []"), "results")
        self.assertRejected(GOOD.replace('command = "make check"', 'command = ""'), "command")
        self.assertRejected(GOOD.replace("timeout_s = 60", "timeout_s = 0"), "timeout_s")
        self.assertRejected(GOOD.replace('CFLAGS = "-O1"', "CFLAGS = 1"), "CFLAGS")
        self.assertRejected(GOOD.replace('needs = ["make"]', 'needs = ["make"]\nsudo = true'), "unknown key")
        self.assertRejected(GOOD.replace('name = "demo"', 'name = "../x"'), "name")
        self.assertRejected(GOOD.replace("[test]", "[tests]"), "tests")
        self.assertRejected("[source\n", "r.toml")

    def test_source_needs_exactly_one_kind(self):
        self.assertRejected(GOOD.replace("[source]", '[source]\npath = "src"'), "either")
        self.assertRejected(GOOD.replace(f'git = "https://example.org/demo.git"\nrev = "{SHA}"', ""), "either")

    def test_local_source_must_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = GOOD.replace(f'git = "https://example.org/demo.git"\nrev = "{SHA}"', 'path = "nope"')
            with self.assertRaises(RecipeError):
                parse(text, pathlib.Path(tmp) / "r.toml")

    def test_unreadable_file_is_named(self):
        with self.assertRaises(RecipeError) as ctx:
            load("/nonexistent/recipe.toml")
        self.assertIn("/nonexistent/recipe.toml", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
