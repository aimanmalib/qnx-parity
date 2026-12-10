"""automake .trs parser and the shared result model."""

import unittest

from qnxparity.model import ParseError, Result, counts, merge, outcomes, short
from qnxparity.parse import parse_file
from tests.helpers import fixture, outcome_map


class TrsTest(unittest.TestCase):
    def test_single_result_uses_the_script_name(self):
        self.assertEqual(outcome_map(parse_file(fixture("automake-pass.trs"))), {"automake-pass": "pass"})
        self.assertEqual(outcome_map(parse_file(fixture("automake-fail.trs"))), {"automake-fail": "fail"})

    def test_tap_driver_file_numbers_each_result(self):
        got = outcome_map(parse_file(fixture("automake-tap-driver.trs")))
        self.assertEqual(got, {
            "automake-tap-driver#1": "pass",
            "automake-tap-driver#2": "skip",   # XFAIL
            "automake-tap-driver#3": "skip",
            "automake-tap-driver#4": "fail",   # XPASS counts as a failure in automake
            "automake-tap-driver#5": "error",
        })

    def test_unknown_keyword_names_file_and_line(self):
        with self.assertRaisesRegex(ParseError, r"automake-bad.trs:1: unknown test result 'MAYBE'"):
            parse_file(fixture("automake-bad.trs"))

    def test_file_without_results(self):
        with self.assertRaisesRegex(ParseError, "no :test-result: line"):
            parse_file(fixture("README.md"), "trs")


class ModelTest(unittest.TestCase):
    def test_result_has_no_duration_field(self):
        self.assertEqual(set(Result.__dataclass_fields__), {"id", "outcome", "detail"})

    def test_outcomes_come_from_defaults(self):
        self.assertEqual(set(outcomes()), {"pass", "fail", "error", "skip"})

    def test_merge_keeps_first_position_and_worst_outcome(self):
        got = merge([Result("a", "pass"), Result("b", "skip"), Result("a", "fail"), Result("a", "pass")])
        self.assertEqual([(r.id, r.outcome) for r in got], [("a", "fail"), ("b", "skip")])
        with self.assertRaises(ValueError):
            merge([Result("a", "flaky")])

    def test_counts_and_short(self):
        self.assertEqual(counts([Result("a", "pass"), Result("b", "pass")])["pass"], 2)
        self.assertEqual(counts([])["error"], 0)
        self.assertEqual(short("\n\n  first  \nsecond"), "first")
        self.assertLessEqual(len(short("x" * 1000)), 200)


if __name__ == "__main__":
    unittest.main()
