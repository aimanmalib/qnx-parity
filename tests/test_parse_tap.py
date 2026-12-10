"""TAP 13/14 parser."""

import unittest

from qnxparity.model import ParseError
from qnxparity.parse import parse_file
from qnxparity.parse.tap import parse, split_description
from tests.helpers import fixture, outcome_map


class TapTest(unittest.TestCase):
    def test_perl_test_more(self):
        got = outcome_map(parse_file(fixture("perl-tap13.tap")))
        self.assertEqual(got, {
            "opens a file": "pass",
            "adds numbers": "fail",
            "#3": "skip",                       # no description: numbered id
            "rounds half to even": "skip",      # TODO not ok = expected failure
            "path handling": "fail",
            "path handling::joins": "pass",
            "path handling::normalises": "fail",
            "escaped \\# hash in name": "pass",
        })

    def test_node_test_runner_with_yaml_and_nested_subtests(self):
        res = {r.id: r for r in parse_file(fixture("node-tap.tap"))}
        self.assertEqual(outcome_map(res.values()), {
            "parses a header": "pass",
            "rejects bad input": "fail",
            "needs ipv6": "skip",
            "reads config": "pass",
            "reads config::from file": "pass",
            "reads config::from env": "skip",
        })
        self.assertEqual(res["rejects bad input"].detail, "Expected values to be strictly equal:")
        self.assertEqual(res["needs ipv6"].detail, "no IPv6 on this target")

    def test_yaml_timing_never_reaches_a_result(self):
        for res in parse_file(fixture("node-tap.tap")):
            self.assertNotIn("duration", res.detail)
            self.assertNotRegex(res.detail, r"\d\s*ms\b")

    def test_truncated_suite_adds_a_plan_error(self):
        got = {r.id: r for r in parse_file(fixture("perl-truncated.tap"))}
        self.assertEqual(got["(plan)"].outcome, "error")
        self.assertEqual(got["(plan)"].detail, "planned 6 tests, saw 3")

    def test_missing_plan_is_an_error(self):
        got = outcome_map(parse("ok 1 - a\nok 2 - b\n"))
        self.assertEqual(got["(plan)"], "error")

    def test_bail_out(self):
        res = {r.id: r for r in parse_file(fixture("tap14-bail-out.tap"))}
        self.assertEqual(res["(bail out)"].outcome, "error")
        self.assertEqual(res["(bail out)"].detail, "cannot mount /data")
        self.assertEqual(res["mounts /data"].outcome, "fail")

    def test_skip_all_plan_gives_no_results_and_no_error(self):
        self.assertEqual(parse_file(fixture("tap14-skip-all.tap")), [])

    def test_todo_pass_and_case_insensitive_directives(self):
        got = outcome_map(parse("1..2\nok 1 - x # todo later\nnot ok 2 - y # Skipped: no device\n"))
        self.assertEqual(got, {"x": "pass", "y": "skip"})

    def test_orphaned_subtest_keeps_its_subtest_name(self):
        text = "1..1\n# Subtest: group\n    ok 1 - inner\n"
        got = outcome_map(parse(text))
        self.assertEqual(got["group::inner"], "pass")
        self.assertEqual(got["(plan)"], "error")

    def test_description_escapes(self):
        self.assertEqual(split_description(r"- a \# b # SKIP why"), ("a # b", "skip", "why"))
        self.assertEqual(split_description("- plain # just a comment"), ("plain", None, ""))

    def test_empty_or_unrelated_text_is_a_named_error(self):
        with self.assertRaisesRegex(ParseError, "out.tap: no TAP test points"):
            parse("hello\nworld\n", "out.tap")

    def test_second_top_level_plan(self):
        with self.assertRaisesRegex(ParseError, r"x.tap:3: a second top-level plan"):
            parse("1..1\nok 1\n1..1\n", "x.tap")


if __name__ == "__main__":
    unittest.main()
