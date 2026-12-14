# 0012: a single-file HTML report built from the committed results

Status: accepted · 2026-12-14

## Context

The Markdown report (`compare`, `examples/*/REPORT.md`) lists differences, but someone who wants to see
what qnx-parity found across all six example suites has to open six files or install the tool. The
results are already in the repository, so a page built from them can be read straight after a clone or a
download, with nothing installed and nothing fetched.

## Decision

1. **A report format, not a one-off page.** `qnxparity/htmlreport.py` renders the same report data as the
   other formats (`report.to_dict`). `compare <folder> --format html` writes one suite;
   `check <folder>... --format html` writes every folder that loaded on one page.
2. **One self-contained file.** The stylesheet (`qnxparity/report.css`) is inlined. The page loads no
   script, font, stylesheet or image from anywhere; links to upstream commits are plain `<a href>`.
   Without JavaScript nothing is lost: passing tests are folded in `<details>`, and the English/Malay
   switch is a pair of radio buttons that CSS reads.
3. **Every test is one row.** Each suite shows its target fingerprints, its upstream commit and the count
   per class, then one `<tr data-class="…">` per test: differences and failures on both first, open;
   tests that pass or skip on both folded below. Every QNX-only result shows the exception class and the
   written reason from `exceptions.toml`, in the language it was written in.
4. **Words live in `qnxparity/report_text.toml`** (`[en]` and `[ms]`, same keys, checked on load); class
   names and exception classes stay as the command line prints them.
5. **Untrusted text is escaped.** Test ids, failure lines, reasons and links come from result and exception
   files, which come from upstream projects; all of it goes through `html.escape`. A test feeds an
   `<img onerror>` id through the renderer.
6. **No durations, no timestamps.** The page has no run time, no test time and no build time of its own,
   in line with the rest of the tool (decision record 0002).
7. **`docs/report/parity-report.html` is generated and committed.** `scripts/parity_report.py --write`
   rebuilds it from `examples/`; `--check` (and `tests/test_html_report.py`) fails when the committed page
   and the results disagree, the same pattern as the README tables (`scripts/examples_table.py`).
8. **The page does not name a commit of this repository.** A committed file cannot contain the commit
   that holds it, and a clean archive has no git history to ask; the upstream commit of each suite and the
   tool version are named instead.

## Not done

- No hosted copy (Pages or a third-party HTML preview). The file is opened locally.
- No filter controls beyond the folded passing tests; a script would add a dependency on JavaScript for
  something the class column already shows.

## Revisit when

A suite grows past a few thousand tests (the page is about 0.6 MB for 1465), or a port project asks for
per-run history, which would be a different report.
