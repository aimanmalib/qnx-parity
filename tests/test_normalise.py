import unittest

from qnxparity.normalise import scrub


class NormaliseTest(unittest.TestCase):
    def test_junit_durations_and_timestamps(self):
        xml = '<testsuite time="1.234" timestamp="2026-12-10T10:00:00"><testcase name="a" time="0.5"/>'
        self.assertEqual(scrub(xml), '<testsuite time="0" timestamp="0"><testcase name="a" time="0"/>')

    def test_tap_and_log_durations(self):
        self.assertEqual(scrub("# time=12.5ms"), "# time=0")
        self.assertEqual(scrub("  duration_ms: 3.2"), "  duration_ms: 0")
        self.assertEqual(scrub("1/3 Test #1: add ....   Passed    0.01 sec"), "1/3 Test #1: add ....   Passed    <t>")
        self.assertEqual(scrub("Total Test time (real) = 2.50 sec"), "Total Test time (real) = <t>")
        self.assertEqual(scrub("took 15ms and 3 µs"), "took <t> and <t>")

    def test_test_names_and_counts_survive(self):
        for text in ("ok 1 - timeout_100ms", "466 tests passed", "not ok 2 - session", "x86_64"):
            self.assertEqual(scrub(text), text)


if __name__ == "__main__":
    unittest.main()
