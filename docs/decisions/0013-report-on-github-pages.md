# 0013: the parity report on GitHub Pages

Status: accepted · 2026-12-14

Replaces: the first "Not done" item of decision record 0012 (no hosted copy).

## Context

GitHub shows an HTML file in a repository as source text, so a link to `docs/report/parity-report.html`
on github.com does not show the report. A reader had to download the file first.

## Decision

1. **The committed file, published as is.** `.github/workflows/pages.yml` copies
   `docs/report/parity-report.html` to `parity-report.html` and `index.html` and deploys only those two
   copies. Nothing is rebuilt in the workflow, so the page is the file that `scripts/parity_report.py --check`
   already keeps equal to `examples/`.
2. **Skipped while the repository is private** (`if: !github.event.repository.private`), so the workflow
   is not red before Pages exists. It runs on a push to `main` and by hand (`workflow_dispatch`).
3. **No secrets, no QNX.** The job checks out the repository and uploads one static file.
4. The README and the submission link to `https://aimanmalib.github.io/qnx-parity/parity-report.html`;
   the file in the repository stays linked for reading without a network.
5. `ci.yml` also gets `workflow_dispatch`, so the host tests can be run on the current commit by hand.

## Revisit when

The report needs more than one file (images, a second page), or the repository moves.
