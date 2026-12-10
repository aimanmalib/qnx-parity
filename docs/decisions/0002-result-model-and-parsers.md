# 0002: Result model and parsers

Status: accepted · 2026-12-11

## Context

The comparison needs the same view of a test suite from two systems. Upstream projects write results in
three common shapes: JUnit XML (pytest, CTest, googletest), TAP (Perl, Node.js and many C suites) and
automake `.trs` files. Each runner has quirks that change the answer if they are read naively.

## Decision

1. **One small model.** `Result(id, outcome, detail)` with `outcome` in `pass`, `skip`, `fail`, `error`
   (listed least to most severe in `defaults.toml`). `detail` is the first line of the failure or skip
   message, cut to a configured length. There is no duration field: per-test times are dropped on read.
2. **Stable ids.** JUnit: `classname::name`, or `name` when the classname is empty or equal to the name (CTest).
   TAP: the description, `#<n>` when there is none, `parent::child` for subtests. `.trs`: the script name,
   `script#<n>` for files with several results. Ids do not contain run-specific values.
3. **Duplicates merge to the worst outcome**, keeping the first position. pytest reports a teardown error
   as a second test case with the same id; a loop in TAP can repeat a description.
4. **An early stop is a result.** A TAP plan that does not match, a missing plan, or `Bail out!` adds an
   `error` result with id `(plan)` or `(bail out)`. Without this, a suite that crashes on QNX would look
   like a shorter suite and the comparison would report "missing" tests instead of the crash.
5. **Runner quirks are data.** CTest's missing-executable skip is read as `error`; `status="disabled"` /
   `notrun` / `suppressed` are skips; TAP TODO and automake `XFAIL` are skips, automake `XPASS` a failure.
   The mappings are tables in `defaults.toml`.
6. **Malformed input is a named error.** `ParseError` carries the file and, when known, the line. XML with
   `DOCTYPE` or `ENTITY` declarations is refused before parsing, since result files come from a remote target.

## Consequences

Fixtures in `tests/fixtures/` are real runner output (pytest 9, CTest 4, googletest 1.15, Perl
`Test::More`, Node.js 22) plus a few hand-written files for formats and failure cases that no local runner
produces. Adding a format means one module in `qnxparity/parse/` and one entry in `PARSERS`.
