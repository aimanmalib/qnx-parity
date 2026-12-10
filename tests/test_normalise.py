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


    def test_host_name_is_replaced(self):
        xml = '<testsuite name="pytest" hostname="ip-10-0-0-7" errors="0">'
        self.assertEqual(scrub(xml), '<testsuite name="pytest" hostname="target" errors="0">')

    def test_paths_into_the_source_tree_become_relative(self):
        xml = ('<testcase file="/tmp/qnx-parity-ab12/googletest/src/samples/s1.cc" line="7"/>'
               '<failure message="/data/home/u/qnx-parity/googletest/src/samples/s1.cc:91&#x0A;x"/>')
        self.assertEqual(scrub(xml, "googletest/src"),
                         '<testcase file="samples/s1.cc" line="7"/><failure message="samples/s1.cc:91&#x0A;x"/>')

    def test_other_paths_are_kept(self):
        text = "/usr/include/stdio.h and /home/x/other/src/a.c"
        self.assertEqual(scrub(text, "googletest/src"), text)


if __name__ == "__main__":
    unittest.main()
