# Changelog

## Unreleased

- Package skeleton with the `run`, `compare`, `explain` and `check` commands.
- Exit codes and target defaults in `qnxparity/defaults.toml`.
- Host test gate and GitHub Actions on Python 3.11 and 3.13.
- Result parsers for JUnit XML (pytest, CTest, googletest), TAP 13/14 and automake `.trs`, normalised to
  pass, fail, error or skip with no durations (decision record 0002).
- `run`: TOML recipes pinned to a commit, a local Linux target and an SSH target for QNX 8.0 (`tar` over
  SSH, own PATH, `nice`, per-step limit, fingerprint before and after), run folders that `compare` reads,
  durations removed from results and logs (decision record 0004).
