# Contributing

- Python 3.11 or newer, standard library only. Every file in `qnxparity/` stays at or under 300 lines.
- Run `bash scripts/gerbang-ujian.sh` before every commit; it needs no network and no QNX target.
- Values that may change (exit codes, defaults, formats) belong in `qnxparity/defaults.toml` or a recipe, not in code.
- Never commit timing figures from a QNX target; results under `examples/` carry outcomes and counts only.
- Record each technical decision as a short file in `docs/decisions/`.
- When the CLI help or the test list changes, regenerate the README images with `scripts/term_svg.py` (commands in the README "See it run" section).
