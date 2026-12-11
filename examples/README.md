# Example results

Each folder holds one recipe's real runs: `qnx/` on a QNX 8.0 target (x86_64, QNX quick-start target
image in QEMU, native clang toolchain on the target), `linux/` on an x86_64 Linux host, both built from the same
pinned upstream commit with the same build options. `REPORT.md` is the output of
`qnx-parity compare <folder> --format md`, and `exceptions.toml` holds the written reason for every
difference. CI runs `qnx-parity check examples/*/ --strict --format junit` on every push ([docs/ci.md](../docs/ci.md)).

The table is generated from the committed results by `python3 scripts/examples_table.py --write`;
a unit test fails if it goes out of date.

<!-- table:begin -->
| Recipe | Upstream commit | Results | Tests | Pass on both | Fail on both (upstream baseline) | QNX-only, explained | Unexplained |
|---|---|---|---:|---:|---:|---:|---:|
| [cjson](cjson/REPORT.md) | [`c859b25`](https://github.com/DaveGamble/cJSON/tree/c859b25da02955fef659d658b8f324b5cde87be3) | junit (1 file) | 22 | 21 | 0 | 1 | 0 |
| [googletest](googletest/REPORT.md) | [`52eb810`](https://github.com/google/googletest/tree/52eb8108c5bdec04579160ae17225d66034bd723) | junit (10 files) | 53 | 52 | 1 | 0 | 0 |
| [more-itertools](more-itertools/REPORT.md) | [`8c1a6ef`](https://github.com/more-itertools/more-itertools/tree/8c1a6ef241b51ff055e89219f050ccf4f15f37f6) | junit (1 file) | 696 | 696 | 0 | 0 | 0 |
<!-- table:end -->

## What each recipe exercises

- **cjson** — a C library built with CMake; CTest runs 22 test programs and writes one JUnit file
  (`ctest --output-junit`). One program crashes only on QNX; the reason, with the evidence gathered on
  both systems, is in [`cjson/exceptions.toml`](cjson/exceptions.toml).
- **googletest** — the C++ framework's own sample suites. Each sample program writes GoogleTest's XML
  report (`--gtest_output=xml`), so results are kept per `TEST()`, not per program. One test fails on
  both systems by design (sample 9 demonstrates a custom failure printer): that is an upstream baseline,
  so it needs no exception.
- **more-itertools** — a pure-Python library. The recipe creates a virtual environment inside its own
  working folder on each target, installs a pinned pytest there, and pytest writes JUnit XML (xunit2).
  Python 3.14 on both sides. All tests have the same outcome on both systems.

Results carry no test durations and no machine names: `run` removes them before anything is written.
