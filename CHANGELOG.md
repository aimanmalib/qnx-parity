# Changelog

## 1.0.0 — 2026-12-15

- Slides: `docs/deck.pdf` (7 slides, built from `deck/kandungan.json`), linked from the README header.
- `docs/tutorial.md` defines the `qnx-parity` command (an alias for `python3 -m qnxparity`) before the first
  step that uses it.
- Package skeleton with the `run`, `compare`, `explain` and `check` commands.
- Exit codes and target defaults in `qnxparity/defaults.toml`.
- Host test gate and GitHub Actions on Python 3.11 and 3.13.
- Result parsers for JUnit XML (pytest, CTest, googletest), TAP 13/14 and automake `.trs`, normalised to
  pass, fail, error or skip with no durations (decision record 0002).
- `run`: TOML recipes pinned to a commit, a local Linux target and an SSH target for QNX 8.0 (`tar` over
  SSH, own PATH, `nice`, per-step limit, fingerprint before and after), run folders that `compare` reads,
  durations removed from results and logs (decision record 0004).
- Recipes for cJSON (CTest), GoogleTest samples (GoogleTest XML, one result per `TEST()`) and
  more-itertools (pytest in a virtual environment on each target), with real QNX 8.0 and Linux results
  in `examples/` and a summary table generated from them (decision records 0005 and 0006).
- `run` also removes machine names (`hostname="…"`) and absolute paths into the recipe's working folder
  from result files.
- `check` takes several folders and writes one JUnit report for CI, requires a target fingerprint on
  both runs, and runs on `examples/` in GitHub Actions; `docs/ci.md` shows a port project how to keep
  QNX results in its repository and gate pull requests on them (decision record 0007).
- `docs/tutorial.md`: a step-by-step codelab built on the real cJSON run, from recipe to CI gate. The README
  names the QNX-specific files and functions, lists the QNX target, toolchain and versions used, and carries
  the examples table, generated from the committed results like the one in `examples/README.md`.
- `import` records result files produced by another test harness (a port's own target scripts) as a run
  folder: durations, timestamps and machine names removed, the `uname -a` line required in the fingerprint,
  `"imported": true` in `run.json`, an existing folder kept unless `--force` (decision record 0009).
- `scripts/demo-explain.sh` replays the explain loop on the committed cJSON results for the docs images;
  issue and pull request templates and a code of conduct under `.github/`.
- README: demo video link in the header and a "Judges in 2 minutes" section; the submission text links the video.
- Submission text: the project description is cut to 889 words (from 1259); every count, recipe, credit and judging-criteria paragraph is kept.
- README and submission text: "How it differs from other QNX test tools" now names qnx-porter as well as setup-qnx, and says what qnx-parity adds (a Linux reference run of the same commit and a written reason for every difference).
- HTML report: `compare --format html` and `check --format html` write one self-contained page (English and Malay, every test one row, the reason for each QNX-only result); `docs/report/parity-report.html` is built from the committed examples by `scripts/parity_report.py` (decision record 0012).
- `scripts/report_shots.py` renders the README image `docs/media/parity-report.png` and five 1500 x 1000 gallery
  cards in `docs/gallery/devpost/` from the committed parity report and terminal media; captions live in
  `gallery.json`, and `docs/hantar/BORANG.md` lists them (unit test `tests/test_gallery.py`).
- README and submission text: one sentence after the video link says the video shows three suites and 771 tests, and the repository now has six suites and 1465 tests; a unit test keeps the second count equal to the committed results.
- Parity report on GitHub Pages: `.github/workflows/pages.yml` publishes the committed `docs/report/parity-report.html` (skipped while the repository is private), the README and the submission link to it, and `ci.yml` can be run by hand (decision record 0013).
