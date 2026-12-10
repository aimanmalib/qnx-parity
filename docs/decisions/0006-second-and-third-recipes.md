# 0006: Second and third recipes — GoogleTest samples and more-itertools

Status: accepted · 2026-12-11

## Context

One recipe (cJSON, ADR 0005) shows the flow but only one result producer: CTest's JUnit file with one
result per test program. A maintainer needs to see that the tool works with the producers real ports
use, at the granularity they report, and for interpreted code as well as C.

## Decision

1. **GoogleTest v1.17.0** (`recipes/googletest.toml`, `52eb8108c5bdec04579160ae17225d66034bd723`), the
   framework's own sample suites (`-Dgtest_build_samples=ON`, gmock off). Each sample writes GoogleTest's
   XML report (`--gtest_output=xml`); the test command runs every sample and fails if any failed, and
   the results glob collects the ten files. Results are per `TEST()` (53), not per program.
2. **more-itertools v10.8.0** (`recipes/more-itertools.toml`, `8c1a6ef241b51ff055e89219f050ccf4f15f37f6`),
   a pure-Python library. The build creates a virtual environment inside the recipe's working folder on
   the target and installs a pinned `pytest==8.4.2` there (an ordinary user, nothing system-wide); pytest
   writes xunit2 JUnit XML. The Linux reference uses Python 3.14 too (the QNX target ships 3.14), so
   language-version differences do not show up as platform differences.
3. **A test failing on both systems gets no exception.** GoogleTest's sample 9 fails
   `CustomOutputTest::Fails` on purpose. It is reported as `both-fail` (upstream baseline); an exception
   for it would be stale under `--strict`, which is the intended rule (ADR 0003): reasons are owed only
   for differences.
4. **Result files are scrubbed of machine-specific text.** pytest writes the host name
   (`hostname="…"`) and GoogleTest writes absolute source paths into its XML (and cJSON's Unity output
   carries them in `system-out`). `run` replaces the host name with `target` and makes paths into the
   recipe's own source folder relative (`[normalise]` in `defaults.toml`). The committed cJSON results
   were scrubbed with the same rule; their comparison is unchanged.
5. **`examples/README.md` table is generated** by `scripts/examples_table.py` from the committed
   results, and `tests/test_examples.py` fails when the table and the results disagree.

## Consequences

- Three producers (CTest JUnit, GoogleTest XML, pytest xunit2), two languages, one QNX-only difference
  explained, one upstream baseline shown, and no unexplained differences across 771 tests.
- zlib stays a candidate for a later recipe; TAP and automake `.trs` remain covered by parser fixtures.
