# Example results

Each folder holds one recipe's real runs: `qnx/` on a QNX 8.0 target (x86_64, QNX quick-start target
image in QEMU, native clang toolchain on the target), `linux/` on an x86_64 Linux host, both built from the same
pinned upstream commit with the same build options (openplc-runtime is the one exception, described below). Python
suites run from a virtual environment on each side. `REPORT.md` is the output of
`qnx-parity compare <folder> --format md`, and `exceptions.toml` holds the written reason for every
difference. CI runs `qnx-parity check examples/*/ --strict --format junit` on every push ([docs/ci.md](../docs/ci.md)).

The table is generated from the committed results by `python3 scripts/examples_table.py --write`;
a unit test fails if it goes out of date.

<!-- table:begin -->
| Recipe | Upstream commit | Results | Tests | Pass or skip on both | Fail on both (upstream baseline) | QNX-only, explained | Unexplained |
|---|---|---|---:|---:|---:|---:|---:|
| [cjson](cjson/REPORT.md) | [`c859b25`](https://github.com/DaveGamble/cJSON/tree/c859b25da02955fef659d658b8f324b5cde87be3) | junit (1 file) | 22 | 21 | 0 | 1 | 0 |
| [filelock](filelock/REPORT.md) | [`129a1ef`](https://github.com/tox-dev/filelock/tree/129a1efb6a0e1c40ff7c0b094db1b888fcb46d93) | junit (1 file) | 111 | 111 | 0 | 0 | 0 |
| [googletest](googletest/REPORT.md) | [`52eb810`](https://github.com/google/googletest/tree/52eb8108c5bdec04579160ae17225d66034bd723) | junit (10 files) | 53 | 52 | 1 | 0 | 0 |
| [h11](h11/REPORT.md) | [`1c5b075`](https://github.com/python-hyper/h11/tree/1c5b07581f058886c8bdd87adababd7d959dc7ca) | junit (1 file) | 78 | 78 | 0 | 0 | 0 |
| [more-itertools](more-itertools/REPORT.md) | [`8c1a6ef`](https://github.com/more-itertools/more-itertools/tree/8c1a6ef241b51ff055e89219f050ccf4f15f37f6) | junit (1 file) | 696 | 696 | 0 | 0 | 0 |
| [openplc-runtime](openplc-runtime/REPORT.md) | [`9fb5e1a`](https://github.com/Autonomy-Logic/openplc-runtime/tree/9fb5e1a29b574806f5aea3a4e78202c7a5d658ee) | junit (2 files); QNX side imported | 505 | 482 | 21 | 2 | 0 |
<!-- table:end -->

## What each recipe exercises

- **cjson** — a C library built with CMake; CTest runs 22 test programs and writes one JUnit file
  (`ctest --output-junit`). One program crashes only on QNX; the reason, with the evidence gathered on
  both systems, is in [`cjson/exceptions.toml`](cjson/exceptions.toml).
- **googletest** — the C++ framework's own sample suites. Each sample program writes GoogleTest's XML
  report (`--gtest_output=xml`), so results are kept per `TEST()`, not per program. One test fails on
  both systems by design (sample 9 demonstrates a custom failure printer): that is an upstream baseline,
  so it needs no exception.
- **filelock** and **h11** — two pure-Python packages that
  [qnx-ports/aports](https://github.com/qnx-ports/aports) packages for QNX (`extra/python3-filelock`,
  `extra/python3-h11`), pinned at the version in their build recipes (filelock 3.18.0, h11 0.16.0). Neither
  is installed on the target image, so each side installs the upstream source at that tag into a virtual
  environment and runs its pytest suite with Python 3.14. filelock's 20 Windows-only tests are skipped on
  both systems; every other test passes on both, and h11 passes all 78. No QNX difference was found
  ([ADR 0011](../docs/decisions/0011-two-packages-from-qnx-ports.md)).
- **more-itertools** — a pure-Python library. The recipe creates a virtual environment inside its own
  working folder on each target, installs a pinned pytest there, and pytest writes JUnit XML (xunit2).
  Python 3.14 on both sides. All tests have the same outcome on both systems.
- **openplc-runtime** — the upstream pytest suites of OpenPLC Runtime v4, from a real QNX port. Its QNX
  side was not run by `qnx-parity run`: it is the port's own target run (upstream `v4.3.2` with the port's
  patches applied, Python 3.14, pytest 9.2), recorded with `qnx-parity import`, which removes durations and
  host names and marks `run.json` as `"imported": true`. The Linux side is the same pinned commit without
  the patches, run by [`recipes/openplc-runtime.toml`](../recipes/openplc-runtime.toml) with Python 3.14
  and the same two pytest sessions (core and Python plugins, OPC-UA left out). 21 tests fail on both
  systems at that upstream commit. Two fail only on QNX, and both reasons are written down in
  [`openplc-runtime/exceptions.toml`](openplc-runtime/exceptions.toml): Linux procfs names a process's
  executable `/proc/<pid>/exe` while QNX uses `/proc/<pid>/exefile` (a gap in the port), and creating a
  symbolic link under `/tmp` fails on the target image used (its file-system layout). Why the QNX side is
  imported is in [ADR 0010](../docs/decisions/0010-openplc-runtime-from-a-real-port.md).

Results carry no test durations and no machine names: `run` removes them before anything is written.
