"""JUnit XML parser on files produced by real runners."""

import unittest

from qnxparity.model import ParseError
from qnxparity.parse import detect, parse_file
from qnxparity.parse.junit import parse
from tests.helpers import fixture, outcome_map

PYTEST = {
    "test_sample::test_adds": "pass",
    "test_sample::test_compares": "fail",
    "test_sample::test_uses_fixture": "error",
    "test_sample::test_network": "skip",
    "test_sample::test_known_bug": "skip",  # xfail is reported as skipped
    "test_sample.TestParse::test_split[a b]": "pass",
    "test_sample.TestParse::test_split[x::y]": "pass",
}


class JUnitTest(unittest.TestCase):
    def test_pytest_xunit1_and_xunit2_give_the_same_results(self):
        for name in ("pytest-xunit1.xml", "pytest-xunit2.xml"):
            with self.subTest(name):
                self.assertEqual(outcome_map(parse_file(fixture(name))), PYTEST)

    def test_failure_detail_is_the_first_message_line(self):
        res = {r.id: r for r in parse_file(fixture("pytest-xunit2.xml"))}
        self.assertEqual(res["test_sample::test_compares"].detail, "assert [1, 2] == [1, 3]")
        self.assertEqual(res["test_sample::test_adds"].detail, "")

    def test_ctest_status_and_missing_executable(self):
        got = outcome_map(parse_file(fixture("ctest.xml")))
        self.assertEqual(got, {
            "parse_ok": "pass",
            "parse_bad": "fail",
            "needs_device": "skip",       # SKIP_RETURN_CODE
            "not_built": "error",         # ctest counts a missing executable as failed
            "turned_off": "skip",         # status="disabled", no <skipped> child
        })

    def test_gtest_nested_suites_skip_and_disabled(self):
        got = outcome_map(parse_file(fixture("gtest.xml")))
        self.assertEqual(got, {
            "Math::Adds": "pass",
            "Math::Divides": "fail",
            "Clock::NeedsMonotonic": "skip",
            "Clock::DISABLED_Drift": "skip",
            "Small/Sizes::Fits/0": "pass",
            "Small/Sizes::Fits/1": "pass",
        })

    def test_duplicate_case_keeps_most_severe_outcome(self):
        xml = ('<testsuite><testcase classname="m" name="t"/>'
               '<testcase classname="m" name="t"><error message="teardown"/></testcase></testsuite>')
        self.assertEqual(outcome_map(parse(xml)), {"m::t": "error"})

    def test_truncated_file_is_a_named_error(self):
        with self.assertRaises(ParseError) as ctx:
            parse_file(fixture("junit-truncated.xml"))
        self.assertIn("junit-truncated.xml", str(ctx.exception))
        self.assertIn("not well-formed", str(ctx.exception))

    def test_entity_declarations_are_refused(self):
        with self.assertRaisesRegex(ParseError, "ENTITY"):
            parse_file(fixture("junit-entity.xml"))

    def test_wrong_root_and_nameless_case(self):
        with self.assertRaisesRegex(ParseError, "root element is <html>"):
            parse("<html/>", "page.xml")
        with self.assertRaisesRegex(ParseError, "no name"):
            parse("<testsuite><testcase classname='x'/></testsuite>")

    def test_format_is_detected_from_the_file_name(self):
        self.assertEqual(detect("out/results/report.xml"), "junit")
        self.assertEqual(detect("t/basic.tap"), "tap")
        self.assertEqual(detect("tests/foo.trs"), "trs")
        with self.assertRaisesRegex(ParseError, "name it in the recipe"):
            detect("results.txt")

    def test_unknown_format_and_missing_file(self):
        with self.assertRaisesRegex(ParseError, "unknown format"):
            parse_file(fixture("ctest.xml"), "yaml")
        with self.assertRaisesRegex(ParseError, "no-such.xml"):
            parse_file(fixture("no-such.xml"))


if __name__ == "__main__":
    unittest.main()
