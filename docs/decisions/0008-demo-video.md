# 0008: The demo video is one real terminal take plus cards drawn from `examples/`

Status: accepted · 2026-12-11

## Context

The hackathon asks for a video under three minutes that shows the project working on the device it was
built for. For a host tool that means a real run against a real QNX 8.0 target, not a mock-up. The QNX
license does not allow publishing benchmark results, so no timing figure from the target may appear,
and a build on the target takes long enough that a real-time recording would be mostly waiting.

## Decision

- **One terminal take, recorded for real.** `video/record.sh SSH_CONFIG` copies `HEAD` into a throwaway
  folder and plays `video/steps.txt` there under `asciinema`: `uname -a` on the target, `run` on QNX,
  `run` on Linux, `compare`, `explain --draft`, the committed reason copied in, `check --strict`, then
  `check examples/*/ --strict`. Every command really runs; `video/play.sh` types it, runs it and prints
  its exit status. The SSH configuration defines the alias `qnx-target`; it is never committed.
- **Idle time is cut, not shown.** `video/cast_trim.py` caps every pause in the take at 1.5 s, so the
  wait while the target builds is a cut rather than a clock. `run` prints no durations (they are
  removed before anything is printed or written; ADR 0002), so none can appear on screen.
- **Cards carry only committed facts.** The test names, the hook ("21 of 22"), the per-recipe counts and
  the total (771) are values in `video/filem.json`; `tests/test_video.py` recomputes each one from
  `examples/*/` and fails if they drift. The reason card summarises `examples/cjson/exceptions.toml`,
  and the QNX-connection card names `qnxparity/targets/ssh.py` and `qnxparity/defaults.toml`.
- **Look.** The logo's palette (deep green ground, amber for QNX, sage for Linux, red for an unexplained
  failure). Familjen Grotesk for words and Liberation Mono for code and the terminal, both under the SIL
  Open Font License and embedded from `video/fonts/` with their licence files. No music.
- **The one memorable moment** is the cJSON grid: 22 tests in two columns, one QNX result hollow and
  marked "no reason" until the written reason fills it.
- **Narration** is spoken in English and burnt in as captions; `video/srt.py` writes the same captions
  to `video/demo.srt` for the upload. The end card carries the repository, licence, tutorial path and the
  QNX trademark notice, and no tool label.
- The rendered file is not committed (size); `video/JANA.json` records its sha256, length and loudness.

## Consequences

- Re-recording needs a live target (`video/record.sh`), about the length of one cJSON run on each side.
- Changing an example (a new result, a new recipe) turns `tests/test_video.py` red until the numbers in
  `video/filem.json` and the narration are updated and the video is built again.
- The terminal take is a cut of a real session; the cut points (`t1_m`..`t3_m`) are take times in
  `video/filem.json`, and the step list beside the terminal is lit at the same take times.

## Undo

Delete `video/` and this record; nothing in `qnxparity/` depends on it.
