import json
import re
import unittest
import xml.etree.ElementTree as ET

from qnxparity.compare import Row, Run
from qnxparity.config import exit_code
from qnxparity.exceptions import Entry, evaluate
from qnxparity.report import header, status, to_dict, to_json, to_junit, to_markdown

REASON = "The QNX resource manager reports EINVAL here where Linux reports ENOTSUP."
TIME = re.compile(r'time="|\d ?(ms|µs|us|ns)\b|duration', re.IGNORECASE)


def sample(strict=False, entries=None):
    rows = [Row("a", "both-pass", "pass", "pass"), Row("b|pipe", "qnx-only-fail", "pass", "fail", "boom"),
            Row("c", "qnx-only-fail", "pass", "error", "crash"), Row("d", "both-fail", "fail", "fail")]
    if entries is None:
        entries = [Entry("c", "platform-difference", REASON, line=3), Entry("gone", "port-gap", REASON, line=8)]
    linux = Run("out/linux", {}, "Linux host 6.8.0 x86_64", {"recipe": "demo", "rev": "0123abc"})
    qnx = Run("out/qnx", {}, "QNX qnx-target 8.0.0 2025/07/30-19:24:35EDT x86pc x86_64\nboot-id 1", {})
    return to_dict(header(linux, qnx), rows, evaluate(rows, entries), strict)


class StatusTest(unittest.TestCase):
    def test_exit_codes(self):
        rows = [Row("t", "qnx-only-fail", "pass", "fail")]
        ok, stale = Entry("t", "port-gap", REASON), Entry("x", "port-gap", REASON)
        self.assertEqual(status(evaluate(rows, []), False), exit_code("unexplained"))
        self.assertEqual(status(evaluate(rows, [ok]), False), exit_code("ok"))
        self.assertEqual(status(evaluate(rows, [ok, stale]), False), exit_code("ok"))
        self.assertEqual(status(evaluate(rows, [ok, stale]), True), exit_code("stale"))
        self.assertEqual(status(evaluate(rows, [stale]), True), exit_code("unexplained"))


class RenderTest(unittest.TestCase):
    def test_dict_header_and_counts(self):
        d = sample()
        self.assertEqual((d["recipe"], d["rev"]), ("demo", "0123abc"))
        self.assertEqual(d["qnx"]["fingerprint"], "QNX qnx-target 8.0.0 2025/07/30-19:24:35EDT x86pc x86_64")
        self.assertEqual(d["counts"]["qnx-only-fail"], 2)
        self.assertEqual(d["unexplained"], ["b|pipe"])
        self.assertEqual([e["match"] for e in d["stale"]], ["gone"])
        self.assertEqual(d["exit"], exit_code("unexplained"))

    def test_markdown(self):
        md = to_markdown(sample())
        self.assertIn("# Parity report: demo", md)
        self.assertIn("`0123abc`", md)
        self.assertIn("| `b\\|pipe` | pass | fail | **none** |", md)
        self.assertIn("platform-difference: " + REASON, md)
        self.assertIn("## Stale exceptions", md)
        self.assertNotIn("## both-pass", md)

    def test_json_round_trip(self):
        self.assertEqual(json.loads(to_json(sample())), sample())

    def test_junit(self):
        root = ET.fromstring(to_junit(sample()))
        self.assertEqual(root.get("name"), "qnx-parity")
        self.assertEqual(root.get("failures"), "1")
        failed = [c.get("name") for c in root if c.find("failure") is not None]
        self.assertEqual(failed, ["b|pipe"])
        stale = [c for c in root if c.get("classname") == "demo.exceptions"]
        self.assertIsNotNone(stale[0].find("skipped"))
        strict = ET.fromstring(to_junit(sample(strict=True)))
        self.assertEqual(strict.get("failures"), "2")

    def test_no_durations_in_any_format(self):
        d = sample()
        for text in (to_markdown(d), to_json(d), to_junit(d)):
            self.assertIsNone(TIME.search(text), text)

    def test_clean_report(self):
        d = sample(entries=[Entry("*", "port-gap", REASON)])
        self.assertEqual(d["exit"], exit_code("ok"))
        self.assertIn("no unexplained difference", to_markdown(d))


if __name__ == "__main__":
    unittest.main()
