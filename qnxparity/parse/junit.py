"""JUnit XML: pytest (xunit1 and xunit2), ``ctest --output-junit`` and googletest ``--gtest_output=xml``.

Every ``<testcase>`` under the root is read, however deeply its ``<testsuite>`` elements nest.
The id is ``classname::name`` (just ``name`` when the classname is empty or repeats the name,
as ctest writes it). ``time`` and ``timestamp`` attributes are ignored.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from qnxparity.config import defaults
from qnxparity.model import ParseError, Result, merge, short

ROOTS = ("testsuites", "testsuite")
# Result files come from a remote machine: refuse entity declarations instead of expanding them.
UNSAFE = re.compile(r"<!(DOCTYPE|ENTITY)", re.IGNORECASE)


def case_id(case: ET.Element) -> str:
    name = (case.get("name") or "").strip()
    cls = (case.get("classname") or "").strip()
    if not name or not cls or cls == name:
        return name
    return f"{cls}::{name}"


def outcome(case: ET.Element) -> tuple[str, str]:
    """Outcome and short detail of one ``<testcase>``."""
    cfg = defaults()["junit"]
    for tag, result in (("error", "error"), ("failure", "fail")):
        node = case.find(tag)
        if node is not None:
            return result, short(node.get("message") or node.text)
    node = case.find("skipped")
    if node is not None:
        message = node.get("message") or node.text or ""
        if any(message.startswith(p) for p in cfg["notrun_error_messages"]):
            return "error", short(message)
        return "skip", short(message)
    if (case.get("status") or "").lower() in cfg["skip_status"]:
        return "skip", short(case.get("status"))
    return "pass", ""


def parse(text: str, source: str = "<junit>") -> list[Result]:
    if UNSAFE.search(text):
        raise ParseError(source, "DOCTYPE or ENTITY declarations are not accepted")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ParseError(source, f"not well-formed XML ({exc})", exc.position[0]) from None
    if root.tag not in ROOTS:
        raise ParseError(source, f"root element is <{root.tag}>, expected <testsuites> or <testsuite>")
    results = []
    for case in root.iter("testcase"):
        test_id = case_id(case)
        if not test_id:
            raise ParseError(source, "a <testcase> has no name attribute")
        kind, detail = outcome(case)
        results.append(Result(test_id, kind, detail))
    return merge(results)
