"""Comparison reports: Markdown and HTML for people, JSON for tools, JUnit XML for CI. No durations, ever."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET

from qnxparity.compare import Row, Run
from qnxparity.config import defaults, exit_code
from qnxparity.exceptions import Entry, Verdict


def status(verdict: Verdict, strict: bool) -> int:
    """Exit code: unexplained difference first, then stale exceptions when ``strict``."""
    if verdict.unexplained:
        return exit_code("unexplained")
    if strict and verdict.stale:
        return exit_code("stale")
    return exit_code("ok")


def _first_line(text: str) -> str:
    return text.splitlines()[0].strip() if text.strip() else ""


def header(linux: Run, qnx: Run) -> dict:
    meta = {**linux.meta, **qnx.meta}
    return {
        "recipe": str(meta.get("recipe", "")),
        "rev": str(meta.get("rev", "")),
        "linux": {"path": linux.path, "fingerprint": _first_line(linux.fingerprint)},
        "qnx": {"path": qnx.path, "fingerprint": _first_line(qnx.fingerprint)},
    }


def _entry(e: Entry) -> dict:
    return {"match": e.match, "class": e.cls, "reason": e.reason, "link": e.link, "line": e.line}


def to_dict(head: dict, rows: list[Row], verdict: Verdict, strict: bool) -> dict:
    classes = defaults()["compare"]["classes"]
    tests = []
    for r in rows:
        item = {"id": r.id, "class": r.cls, "linux": r.linux, "qnx": r.qnx}
        if r.detail:
            item["detail"] = r.detail
        if r.id in verdict.explained:
            item["exception"] = _entry(verdict.explained[r.id])
        tests.append(item)
    return {
        **head,
        "exit": status(verdict, strict),
        "strict": strict,
        "counts": {c: sum(1 for r in rows if r.cls == c) for c in classes},
        "unexplained": [r.id for r in verdict.unexplained],
        "stale": [_entry(e) for e in verdict.stale],
        "incomplete": [{**_entry(e), "problem": e.problem()} for e in verdict.incomplete],
        "tests": tests,
    }


def to_json(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _cell(text: str | None) -> str:
    return (text or "—").replace("|", "\\|").replace("\n", " ")


def verdict_text(data: dict) -> str:
    if data["unexplained"]:
        return f"{len(data['unexplained'])} difference(s) without a reason"
    if data["exit"] == exit_code("stale"):
        return f"{len(data['stale'])} stale exception(s) with --strict"
    return "no unexplained difference"


def to_markdown(data: dict) -> str:
    limit = int(defaults()["report"]["md_rows_max"])
    title = data["recipe"] or "qnx-parity"
    out = [f"# Parity report: {title}", ""]
    if data["rev"]:
        out.append(f"- Upstream revision: `{data['rev']}`")
    for side in ("qnx", "linux"):
        fp = data[side]["fingerprint"] or "not recorded"
        out.append(f"- {side.upper() if side == 'qnx' else 'Linux'} target: `{_cell(fp)}`")
    out.append(f"- Result: **{verdict_text(data)}** (exit {data['exit']})")
    out += ["", "| Class | Tests |", "|---|---:|"]
    out += [f"| {c} | {n} |" for c, n in data["counts"].items()]
    groups: dict[str, list[dict]] = {}
    for t in data["tests"]:
        if t["class"] != "both-pass":
            groups.setdefault(t["class"], []).append(t)
    for cls in data["counts"]:
        items = groups.get(cls, [])
        if not items:
            continue
        out += ["", f"## {cls}", "", "| Test | Linux | QNX | Reason |", "|---|---|---|---|"]
        for t in items[:limit]:
            exc = t.get("exception")
            why = f"{exc['class']}: {exc['reason']}" if exc else ("**none**" if t["id"] in data["unexplained"] else "")
            out.append(f"| `{_cell(t['id'])}` | {_cell(t['linux'])} | {_cell(t['qnx'])} | {_cell(why)} |")
        if len(items) > limit:
            out.append(f"| … {len(items) - limit} more | | | |")
    for key, label in (("stale", "Stale exceptions"), ("incomplete", "Incomplete exceptions")):
        if data[key]:
            out += ["", f"## {label}", ""]
            out += [f"- line {e['line']}: `{_cell(e['match'])}`" + (f": {e['problem']}" if e.get("problem") else "")
                    for e in data[key]]
    return "\n".join(out) + "\n"


def junit_suite(data: dict) -> ET.Element:
    """One test case per test id; a difference without a reason (and, with --strict, a stale entry) fails."""
    name = data["recipe"] or "parity"
    suite = ET.Element("testsuite", name=name)
    failures = 0
    for t in data["tests"]:
        case = ET.SubElement(suite, "testcase", classname=name, name=t["id"])
        if t["id"] in data["unexplained"]:
            failures += 1
            msg = f"{t['class']} without a reason (linux={t['linux'] or 'missing'}, qnx={t['qnx'] or 'missing'})"
            ET.SubElement(case, "failure", message=msg).text = t.get("detail", "")
        elif "exception" in t:
            ET.SubElement(case, "system-out").text = f"{t['exception']['class']}: {t['exception']['reason']}"
    for e in data["stale"]:
        case = ET.SubElement(suite, "testcase", classname=f"{name}.exceptions", name=e["match"])
        if data["strict"]:
            failures += 1
            ET.SubElement(case, "failure", message=f"stale exception at line {e['line']}: matches no difference")
        else:
            ET.SubElement(case, "skipped", message="stale exception (fails with --strict)")
    _counts(suite, failures, 0)
    return suite


def error_suite(folder: str, message: str) -> ET.Element:
    """A folder that could not be checked at all: one test case carrying the error."""
    suite = ET.Element("testsuite", name=folder)
    case = ET.SubElement(suite, "testcase", classname=folder, name="load")
    ET.SubElement(case, "error", message=message)
    _counts(suite, 0, 1)
    return suite


def _counts(el: ET.Element, failures: int, errors: int, tests: int | None = None) -> None:
    el.set("tests", str(len(el) if tests is None else tests))
    el.set("failures", str(failures))
    el.set("errors", str(errors))


def _xml(el: ET.Element) -> str:
    ET.indent(el)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(el, encoding="unicode") + "\n"


def to_junit(data: dict) -> str:
    suite = junit_suite(data)
    suite.set("name", str(defaults()["report"]["junit_suite"]))
    return _xml(suite)


def to_junit_many(suites: list[ET.Element]) -> str:
    """Several checked folders in one file, as CI test-report tools expect it."""
    root = ET.Element("testsuites", name=str(defaults()["report"]["junit_suite"]))
    root.extend(suites)
    _counts(root, *(sum(int(s.get(k, "0")) for s in suites) for k in ("failures", "errors")),
            tests=sum(int(s.get("tests", "0")) for s in suites))
    return _xml(root)


def to_html(data: dict) -> str:
    from qnxparity import htmlreport  # loaded only when asked for
    return htmlreport.to_html(data)


RENDER = {"md": to_markdown, "json": to_json, "junit": to_junit, "html": to_html}
