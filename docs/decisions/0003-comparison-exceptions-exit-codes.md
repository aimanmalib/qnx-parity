# 0003: Comparison classes, exceptions file and exit codes

Status: accepted · 2026-12-11

## Context

A raw count such as "466 of 489 pass on QNX" does not say which failures also happen on Linux, which are
real QNX issues, and whether an old explanation is still true. The comparison has to put every test in one
class, demand a written reason where it matters, and give CI a stable exit code.

## Decision

1. **Six classes.** For each test id seen on either side: `both-pass`, `both-fail` (an upstream baseline),
   `qnx-only-fail`, `qnx-only-pass`, `missing-on-qnx`, `missing-on-linux`. `fail` and `error` count as failing;
   `pass` and `skip` do not. The list of failing outcomes is `[compare] failing` in `defaults.toml`.
2. **Two classes need a reason:** `qnx-only-fail` and `missing-on-qnx` (`[compare] needs_reason`). A test that
   disappears on QNX can hide a crash or a build gap just as well as a failure can.
3. **Exceptions file.** `exceptions.toml` holds `[[exception]]` tables with `match` (an exact test id, or a
   glob), `class` (`upstream-baseline`, `platform-difference`, `port-gap`, `environment`), `reason` (at least
   20 characters) and an optional `link`. An exact id is tried before glob matching, so pytest ids such as
   `test_x[4096]` work without escaping. The first complete entry that matches a test explains it.
4. **Malformed versus incomplete.** Bad TOML, an unknown key, a non-string value, a missing `match` or an
   unknown class is an error that names the file and line (exit `error`). An entry with an empty class or a
   short reason is *incomplete*: it is reported and explains nothing, so the test stays unexplained (exit
   `unexplained`). This is the state `explain --draft` leaves behind on purpose.
5. **Stale entries.** A complete entry that explains no difference (the test passes again, or no test matches
   the pattern any more) is stale. It is always reported and fails only with `--strict`, so a fix on the QNX
   side does not break CI until someone chooses to tighten it.
6. **Exit codes** come from `defaults.toml` [exit]: `ok` when every difference has a reason, `unexplained`
   when one does not, `stale` with `--strict`, `error` when a run folder or the exceptions file cannot be read,
   `usage` for a bad command line. Unexplained wins over stale.
7. **Reports** in Markdown, JSON and JUnit XML. The header names the recipe, the pinned upstream revision and
   the first line of each target fingerprint. The JUnit report has one test case per test id; only an
   unexplained difference (and, with `--strict`, a stale entry) fails. No report has a duration field.
8. **Run folder layout.** `results/` (or the folder itself) holds result files, `fingerprint.txt` the target
   identity, and an optional `run.json` the recipe name, revision and result format. An example folder holds
   `linux/`, `qnx/` and `exceptions.toml`, so `compare <folder>` and `check <folder>` need no other options.

## Consequences

`check` already works on committed folders; CI wiring and its documentation come later. Skips that differ
between the two targets are visible in the report but do not need a reason; if that proves too lenient,
`failing` can grow to include `skip` without code changes.
