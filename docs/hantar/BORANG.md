# Submission form: image gallery

The project text for the form is [HANTAR.md](HANTAR.md). This file covers the form's image gallery only.

| Field | Form limit | What goes in |
|---|---|---|
| Image gallery | JPG, PNG or GIF, 5 MB, 3:2 | The PNG files in `docs/gallery/devpost/` (1500 x 1000), in the order below, with the captions below |

The first image is also the thumbnail. Each caption is 119 characters or fewer and uses only numbers that appear
in its source file. The cards are rendered by `scripts/report_shots.py --render` from the committed parity
report and terminal media; the table below is written by `scripts/report_shots.py --text` from
`docs/gallery/devpost/gallery.json`, and a unit test fails if it goes out of date.

<!-- gallery:begin -->
| Image | Caption | Source |
|---|---|---|
| `1-summary.png` | One page for six upstream suites: 1465 tests run on QNX 8.0 and on Linux from the same commit, each given a class. | `docs/report/parity-report.html` |
| `2-qnx-only.png` | Two OpenPLC tests fail only on QNX 8.0. Each row shows the Linux result, the QNX result and the written reason. | `docs/report/parity-report.html` |
| `3-check.png` | check over the six committed suites on a plain host: no unexplained difference, exit 0. CI runs the same gate. | `docs/media/check-examples.svg` |
| `4-explain.png` | The explain loop on the real cJSON results: check fails, a reason is drafted and written, then check passes. | `docs/media/explain-loop.svg` |
| `5-bahasa.png` | The same report in Bahasa Melayu. Both languages are in one HTML file with no outside resources; one switch flips them. | `docs/report/parity-report.html` |
<!-- gallery:end -->
