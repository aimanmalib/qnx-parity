"""Shared test helpers."""

import pathlib

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"


def fixture(name: str) -> pathlib.Path:
    return FIXTURES / name


def outcome_map(results) -> dict:
    return {r.id: r.outcome for r in results}


_TAGS = {"fail": "failure", "error": "error", "skip": "skipped"}


def write_run(folder, outcomes: dict, fingerprint: str = "", meta: dict | None = None,
              name: str = "suite.xml") -> pathlib.Path:
    """Write a run folder: results/<name> as JUnit XML with ``{test id: outcome}``, plus optional files."""
    import json
    from xml.sax.saxutils import quoteattr

    folder = pathlib.Path(folder)
    (folder / "results").mkdir(parents=True, exist_ok=True)
    cases = []
    for tid, outcome in outcomes.items():
        tag = _TAGS.get(outcome)
        body = f'<{tag} message="{outcome} in {tid}"/>' if tag else ""
        cases.append(f'<testcase classname="" name={quoteattr(tid)}>{body}</testcase>')
    xml = '<?xml version="1.0"?>\n<testsuite name="s">' + "".join(cases) + "</testsuite>\n"
    (folder / "results" / name).write_text(xml, encoding="utf-8")
    if fingerprint:
        (folder / "fingerprint.txt").write_text(fingerprint + "\n", encoding="utf-8")
    if meta is not None:
        (folder / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    return folder
