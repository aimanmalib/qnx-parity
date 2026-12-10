# Test fixtures

Small result files used by the parser tests. None contain upstream source code.

| File | Produced by |
|---|---|
| `pytest-xunit1.xml`, `pytest-xunit2.xml` | pytest 9.1 `--junitxml` with `junit_family=xunit1` / `xunit2`, on a seven-test sample file written for this repository |
| `ctest.xml` | CTest 4.x `--output-junit` on a five-test CMake project written for this repository (pass, fail, `SKIP_RETURN_CODE`, missing executable, `DISABLED`) |
| `gtest.xml` | googletest 1.15.2 (BSD-3-Clause) `--gtest_output=xml` on a sample test written for this repository (pass, fail, `GTEST_SKIP`, `DISABLED_`, value-parameterised) |
| `perl-tap13.tap` | Perl `Test::More` (TAP 13 style, subtest, SKIP, TODO, escaped `#`) |
| `node-tap.tap` | Node.js 22 `node --test --test-reporter=tap` (YAML diagnostics, nested subtests, SKIP, TODO) |
| `perl-truncated.tap` | first four lines of `perl-tap13.tap` — a suite that stopped early |
| `tap14-bail-out.tap`, `tap14-skip-all.tap` | written by hand from the TAP 14 specification |
| `junit-truncated.xml`, `junit-entity.xml` | malformed input: a cut-off file and a file with an entity declaration |
| `automake-*.trs` | written by hand from the automake manual, section "Log files generation and test results recording" |

Host paths in the generated files were replaced with `/work` and host names with `build-host`.
Per-test `time` attributes are kept as produced on the Linux host: the parsers must ignore them.
