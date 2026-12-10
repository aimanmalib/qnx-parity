import tomllib
import unittest

from qnxparity.compare import Row
from qnxparity.exceptions import Entry, ExceptionsError, draft, evaluate, parse

REASON = "QNX has no /proc/self/maps, so the test cannot read its own mappings."


def row(tid, cls="qnx-only-fail", linux="pass", qnx="fail"):
    return Row(tid, cls, linux, qnx, "")


def entry_toml(match, cls="platform-difference", reason=REASON, extra=""):
    return f'[[exception]]\nmatch = "{match}"\nclass = "{cls}"\nreason = "{reason}"\n{extra}'


class ParseTest(unittest.TestCase):
    def test_valid_file(self):
        text = "# header\n\n" + entry_toml("a::b", extra='link = "https://example.org/1"\n') + "\n" + entry_toml("c::*")
        entries = parse(text)
        self.assertEqual([e.match for e in entries], ["a::b", "c::*"])
        self.assertEqual([e.line for e in entries], [3, 9])
        self.assertEqual(entries[0].link, "https://example.org/1")
        self.assertEqual(entries[0].problem(), "")

    def test_empty_file_has_no_entries(self):
        self.assertEqual(parse(""), [])

    def test_invalid_class_names_the_line(self):
        text = entry_toml("a") + "\n" + entry_toml("b", cls="qnx-bug")
        with self.assertRaises(ExceptionsError) as ctx:
            parse(text, "ex.toml")
        self.assertIn("ex.toml:6", str(ctx.exception))
        self.assertIn("qnx-bug", str(ctx.exception))

    def test_unknown_key_missing_match_wrong_type(self):
        bad = [
            entry_toml("a", extra="owner = \"me\"\n"),
            '[[exception]]\nclass = "port-gap"\nreason = "x"\n',
            '[[exception]]\nmatch = "a"\nclass = "port-gap"\nreason = 5\n',
            'match = "a"\n',
            "[[exception\n",
        ]
        for text in bad:
            with self.assertRaises(ExceptionsError, msg=text):
                parse(text)

    def test_short_or_empty_reason_is_incomplete_not_fatal(self):
        short, empty_cls = parse(entry_toml("a", reason="flaky") + "\n" + entry_toml("b", cls=""))
        self.assertIn("shorter than 20", short.problem())
        self.assertEqual(empty_cls.problem(), "class is empty")


class EvaluateTest(unittest.TestCase):
    def test_explained_unexplained_and_stale(self):
        rows = [row("a::x"), row("a::y"), row("b::z"), row("ok", "both-pass", "pass", "pass"),
                row("gone", "missing-on-qnx", "pass", None), row("base", "both-fail", "fail", "fail")]
        entries = [Entry("a::*", "port-gap", REASON, line=1), Entry("ok", "environment", REASON, line=5),
                   Entry("old::test", "port-gap", REASON, line=9)]
        v = evaluate(rows, entries)
        self.assertEqual(sorted(v.explained), ["a::x", "a::y"])
        self.assertEqual([r.id for r in v.unexplained], ["b::z", "gone"])
        # "ok" now passes on both sides and "old::test" matches nothing: both are stale.
        self.assertEqual([e.match for e in v.stale], ["ok", "old::test"])

    def test_test_that_now_passes_makes_its_exception_stale(self):
        e = Entry("t", "port-gap", REASON)
        self.assertFalse(evaluate([row("t")], [e]).stale)
        self.assertEqual(evaluate([row("t", "both-pass", "pass", "pass")], [e]).stale, [e])

    def test_exact_id_with_glob_characters(self):
        tid = "test_mod.py::test_sizes[4096]"
        v = evaluate([row(tid)], [Entry(tid, "port-gap", REASON)])
        self.assertIn(tid, v.explained)

    def test_incomplete_entry_explains_nothing(self):
        e = Entry("t", "", "")
        v = evaluate([row("t")], [e])
        self.assertEqual([r.id for r in v.unexplained], ["t"])
        self.assertEqual(v.incomplete, [e])
        self.assertEqual(v.stale, [])


class DraftTest(unittest.TestCase):
    def test_draft_parses_back_as_incomplete_entries(self):
        odd = 'we"ird\\id\x7f ünï'
        text = draft([row("a::b"), Row(odd, "missing-on-qnx", "pass", None, "Segmentation fault")])
        self.assertIn("# missing-on-qnx: linux=pass qnx=missing", text)
        self.assertIn("# Segmentation fault", text)
        entries = parse(text)
        self.assertEqual([e.match for e in entries], ["a::b", odd])
        self.assertTrue(all(e.problem() for e in entries))
        tomllib.loads(text)

    def test_nothing_to_draft(self):
        self.assertEqual(draft([]), "")


if __name__ == "__main__":
    unittest.main()
