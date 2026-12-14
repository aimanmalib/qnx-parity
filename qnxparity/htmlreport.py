"""Single-file HTML report: every test of one or more comparisons, with the reason for each difference.

The page carries its own CSS (``report.css``) and both languages of ``report_text.toml``; it loads
nothing from the network and runs no script. A radio pair switches language with CSS alone.
Everything that comes from result or exception files is escaped. No durations, ever.
"""

from __future__ import annotations

import html
import re
import tomllib
from functools import lru_cache
from importlib import resources

from qnxparity import __version__
from qnxparity.config import defaults, exit_code

LANGS = ("en", "ms")
CODE = re.compile(r"`([^`]+)`")
BREAK = re.compile(r"(::|[./_])")


class TextError(ValueError):
    """report_text.toml is missing a language or a key."""


def _flat(table: dict, prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in table.items():
        if isinstance(value, dict):
            out.update(_flat(value, f"{prefix}{key}."))
        else:
            out[f"{prefix}{key}"] = str(value)
    return out


def parse_texts(text: str) -> dict[str, dict[str, str]]:
    """Both languages of the report text, flattened; every key must exist in every language."""
    data = tomllib.loads(text)
    missing_lang = [lang for lang in LANGS if not isinstance(data.get(lang), dict)]
    if missing_lang:
        raise TextError(f"report_text.toml: missing [{', '.join(missing_lang)}]")
    flat = {lang: _flat(data[lang]) for lang in LANGS}
    keys = set().union(*(f.keys() for f in flat.values()))
    for lang in LANGS:
        gap = sorted(keys - flat[lang].keys())
        if gap:
            raise TextError(f"report_text.toml: [{lang}] lacks {', '.join(gap)}")
    return flat


@lru_cache(maxsize=1)
def texts() -> dict[str, dict[str, str]]:
    return parse_texts(resources.files("qnxparity").joinpath("report_text.toml").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def stylesheet() -> str:
    return resources.files("qnxparity").joinpath("report.css").read_text(encoding="utf-8")


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _fill(template: str, values: dict) -> str:
    """Escape the template and its values, then mark `code` spans."""
    out = esc(template)
    for name, value in values.items():
        out = out.replace("{" + name + "}", esc(value))
    return CODE.sub(r"<code>\1</code>", out)


def t(key: str, tag: str = "span", **values) -> str:
    """One text in both languages, each in its own element; CSS shows the chosen one.

    A text that reads the same in every language is written once, with no lang attribute.
    """
    same = {texts()[lang][key] for lang in LANGS}
    if len(same) == 1:
        return f"<{tag}>{_fill(same.pop(), values)}</{tag}>"
    return "".join(f'<{tag} lang="{lang}">{_fill(texts()[lang][key], values)}</{tag}>' for lang in LANGS)


def _classes() -> list[str]:
    return list(defaults()["compare"]["classes"])


def _needs_reason() -> list[str]:
    return list(defaults()["compare"]["needs_reason"])


def _outcome(value: str | None) -> str:
    if value is None:
        return f'<span class="o missing">{t("outcome_missing")}</span>'
    return f'<span class="o {esc(value)}">{esc(value)}</span>'


def _verdict(data: dict) -> str:
    if data["unexplained"]:
        return f'<span class="verdict bad">{t("verdict_unexplained", n=len(data["unexplained"]))}</span>'
    if data["exit"] == exit_code("stale"):
        return f'<span class="verdict bad">{t("verdict_stale", n=len(data["stale"]))}</span>'
    return f'<span class="verdict">{t("verdict_ok")}</span>'


def _reason(test: dict, unexplained: set[str]) -> str:
    exc = test.get("exception")
    if exc:
        link = f' <a href="{esc(exc["link"])}">{t("more_link")}</a>' if exc.get("link") else ""
        return f'<span class="exc">{esc(exc["class"])}</span><p>{esc(exc["reason"])}</p>{link}'
    if test["id"] in unexplained:
        return f'<span class="none">{t("no_reason")}</span>'
    if test["class"] == "both-fail":
        return f'<span class="base">{t("not_needed")}</span>'
    return ""  # passes or skips on both: nothing to explain


def _breakable(test_id: str) -> str:
    """Escaped test id with line-break hints after its separators (long pytest ids)."""
    return BREAK.sub(r"\1<wbr>", esc(test_id))


def _row(test: dict, unexplained: set[str]) -> str:
    detail = f'<span class="detail">{esc(test["detail"])}</span>' if test.get("detail") else ""
    cls = esc(test["class"])
    side = {s: f'<td><span class="lbl">{t("th_" + s)}</span>{_outcome(test[s])}</td>' for s in ("linux", "qnx")}
    return (f'<tr data-class="{cls}"><td class="id">{_breakable(test["id"])}{detail}</td>'
            f'{side["linux"]}{side["qnx"]}'
            f'<td class="cls">{cls}{"" if test["class"] == "both-pass" else t("class_help." + test["class"], "small")}</td>'
            f'<td class="why">{_reason(test, unexplained)}</td></tr>')


def _table(rows: list[str]) -> str:
    head = "".join(f"<th>{t(k)}</th>" for k in ("th_test", "th_linux", "th_qnx", "th_class", "th_reason"))
    return f'<div class="scroll"><table class="tests"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def _fact(key: str, value: str) -> str:
    return f"<dt>{t(key)}</dt><dd>{value}</dd>"


def _rev(data: dict, extra: dict) -> str:
    rev = data.get("rev") or ""
    if not rev:
        return t("not_recorded")
    short = f'<code>{esc(rev[:12])}</code>'
    return f'<a href="{esc(extra["url"])}">{short}</a>' if extra.get("url") else short


def anchor(data: dict) -> str:
    return "suite-" + re.sub(r"[^a-z0-9-]+", "-", (data.get("recipe") or "parity").lower()).strip("-")


def suite(data: dict, extra: dict | None = None) -> str:
    """One comparison: header facts, counts per class, open rows for differences, both-pass folded."""
    extra = extra or {}
    order = {c: i for i, c in enumerate(_classes())}
    tests = sorted(data["tests"], key=lambda x: (order.get(x["class"], len(order)), x["id"]))
    unexplained = set(data["unexplained"])
    shown = [_row(x, unexplained) for x in tests if x["class"] != "both-pass"]
    folded = [_row(x, unexplained) for x in tests if x["class"] == "both-pass"]
    fp = {side: data[side]["fingerprint"] for side in ("qnx", "linux")}
    facts = (_fact("upstream", _rev(data, extra))
             + "".join(_fact(f"{side}_target", f'<code>{esc(fp[side])}</code>' if fp[side] else t("not_recorded"))
                       for side in ("qnx", "linux")))
    zero = ' class="zero"'
    counts = "".join(f'<li data-c="{esc(c)}"{"" if n else zero}><b>{n}</b>{esc(c)}</li>'
                     for c, n in data["counts"].items())
    parts = [f'<section class="suite" id="{anchor(data)}">',
             f'<h2><span class="name">{esc(data.get("recipe") or "parity")}</span>{_verdict(data)}</h2>',
             f'<dl class="facts">{facts}</dl><ul class="counts">{counts}</ul>',
             f'<h3>{t("open_rows")}</h3>',
             _table(shown) if shown else f'<p class="empty">{t("open_none")}</p>']
    if folded:
        parts.append(f'<details><summary>{t("passing", n=len(folded))}</summary>{_table(folded)}</details>')
    parts.append("</section>")
    return "\n".join(parts)


def _summary(items: list[tuple[dict, dict]]) -> str:
    cols = ("col_recipe", "col_rev", "col_format", "col_tests", "col_both_pass", "col_both_fail",
            "col_explained", "col_unexplained")
    num = ' class="n"'
    head = "".join(f'<th{num if i > 2 else ""}>{t(c)}</th>' for i, c in enumerate(cols))
    rows = []
    for data, extra in items:
        n = data["counts"]
        differing = sum(n.get(c, 0) for c in _needs_reason())
        cells = [f'<a href="#{anchor(data)}">{esc(data.get("recipe") or "parity")}</a>', _rev(data, extra),
                 esc(extra.get("format", "")) or t("nothing")]
        cells += [f'<td class="n">{v}</td>' for v in (sum(n.values()), n.get("both-pass", 0), n.get("both-fail", 0),
                                                       differing - len(data["unexplained"]), len(data["unexplained"]))]
        rows.append("<tr>" + "".join(c if c.startswith("<td") else f"<td>{c}</td>" for c in cells) + "</tr>")
    return (f'<h2>{t("summary")}</h2><div class="scroll"><table class="suites"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def render(items: list[tuple[dict, dict]], committed: bool = False) -> str:
    """The whole page for one or more (report data, extra) pairs.

    ``extra`` may carry ``url`` (link for the upstream commit) and ``format`` (result-file summary).
    ``committed`` picks the footer sentence for the file built from examples/.
    """
    total = sum(sum(d["counts"].values()) for d, _ in items)
    differ = sum(d["counts"].get(c, 0) for d, _ in items for c in _needs_reason())
    unexplained = sum(len(d["unexplained"]) for d, _ in items)
    lede = t("lede", "span", tests=total, suites=len(items), differ=differ)
    if unexplained:
        lede += " " + t("lede_unexplained", unexplained=unexplained)
    source = t("source_committed" if committed else "source_cli", version=__version__)
    switch = "".join(f'<label for="l-{lang}" lang="{lang}">{esc(texts()[lang]["switch_name"])}</label>' for lang in LANGS)
    body = "\n".join(suite(d, x) for d, x in items)
    summary = _summary(items) if len(items) > 1 else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="qnx-parity {esc(__version__)}">
<title>{esc(texts()["en"]["doc_title"])}</title>
<style>
{stylesheet()}</style>
</head>
<body>
<input class="lang" type="radio" name="lang" id="l-en" checked aria-label="English">
<input class="lang" type="radio" name="lang" id="l-ms" aria-label="Bahasa Melayu">
<div class="page">
<header class="top"><p class="mark">qnx-parity</p><div class="switch" role="group">{t("switch")}{switch}</div></header>
<main>
<h1>{t("title")}</h1>
<p class="lede">{lede}</p>
<p class="source">{source}</p>
{summary}
{body}
</main>
</div>
</body>
</html>
"""


def to_html(data: dict) -> str:
    """``compare --format html``: one comparison on its own page."""
    return render([(data, {})])
