# 0005: First upstream recipe — cJSON on QNX 8.0

Status: accepted · 2026-12-11

## Context

The first end-to-end run on a real QNX 8.0 target had to use an upstream project with a permissive
license, a test suite that writes machine-readable results, and a build that works with the native
toolchain on the QNX quick-start target (clang `x86_64-pc-qnx`, CMake, GNU make). Candidates, in order:
cJSON (MIT, CTest), zlib (zlib license, CTest), googletest (BSD-3-Clause).

## Decision

1. **cJSON v1.7.19** (`recipes/cjson.toml`, commit `c859b25da02955fef659d658b8f324b5cde87be3`), with CTest
   writing JUnit XML (`ctest --output-junit`). One test id per CTest program (22 programs). It built
   natively on QNX, so zlib and googletest were not needed for this slice.
2. **Upstream build options only, no patches.** With its default compiler flags cJSON compiles with
   `-std=c89`, and the build stops on QNX 8.0 because `<stdlib.h>` declares `static inline` functions,
   which C89 does not have (`unknown type name 'inline'`). The recipe sets cJSON's own switch
   `-DENABLE_CUSTOM_COMPILER_FLAGS=OFF` on both targets, so both sides build the same tree with the same
   options. `-DCMAKE_POLICY_VERSION_MINIMUM=3.5` lets CMake 4 configure cJSON's old minimum version.
3. **The one QNX-only failure is explained, not hidden.** `misc_tests` crashes (SIGSEGV) on QNX in
   `cjson_should_not_follow_too_deep_circular_references`, which recurses up to 10000 levels. Evidence
   gathered before choosing the class `platform-difference`: on Linux the same test also crashes with
   `ulimit -s 512`; on QNX every test in the program passes when built with `-DCJSON_CIRCULAR_LIMIT=1000`,
   and `ulimit -s unlimited` does not raise the main-thread stack. The reason is in
   `examples/cjson/exceptions.toml`.
4. **Committed example = run folders without the build log.** `examples/cjson/{linux,qnx}` hold the
   result files, `fingerprint.txt` and `run.json` from `run`; `REPORT.md` is the output of
   `compare --format md`. Logs stay local (they are long and name temporary folders). The host gate
   runs `check --strict` on every example, and `tests/test_examples.py` checks that the QNX fingerprint
   is QNX 8.0 and that no file holds a test duration or a private host name.
5. **Host prerequisite for the Linux side:** CMake (any 3.x/4.x; the PyPI `cmake` package works without
   root). The QNX side uses the CMake that ships on the target.

## Consequences

- The cJSON result shows what the tool is for: 21 programs pass on both systems, and the one difference
  carries a reason a reviewer can check.
- A second and third recipe (other result formats) follow in their own slice; zlib and googletest remain
  candidates.
