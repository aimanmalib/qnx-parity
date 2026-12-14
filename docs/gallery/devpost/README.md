# Submission gallery (3:2)

Rendered by `python3 scripts/report_shots.py --render` from `gallery.json`. Do not edit the images or the table by hand.

Each image is a 1500 x 1000 PNG of the committed parity report ([`docs/report/parity-report.html`](../../report/parity-report.html))
or of the committed terminal media in `docs/media/`. The first one is the thumbnail.

<!-- gallery:begin -->
| Image | Caption | Source |
|---|---|---|
| `1-summary.png` | One page for six upstream suites: 1465 tests run on QNX 8.0 and on Linux from the same commit, each given a class. | `docs/report/parity-report.html` |
| `2-qnx-only.png` | Two OpenPLC tests fail only on QNX 8.0. Each row shows the Linux result, the QNX result and the written reason. | `docs/report/parity-report.html` |
| `3-check.png` | check over the six committed suites on a plain host: no unexplained difference, exit 0. CI runs the same gate. | `docs/media/check-examples.svg` |
| `4-explain.png` | The explain loop on the real cJSON results: check fails, a reason is drafted and written, then check passes. | `docs/media/explain-loop.svg` |
| `5-bahasa.png` | The same report in Bahasa Melayu. Both languages are in one HTML file with no outside resources; one switch flips them. | `docs/report/parity-report.html` |
<!-- gallery:end -->
