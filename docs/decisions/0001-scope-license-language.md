# 0001: Scope, license and language

Status: accepted · 2026-12-11

## Context

Projects ported to QNX 8.0 usually report their upstream test suite as a single count ("466 of 489 pass").
That number does not say which failures also happen on Linux, which ones are real QNX differences, or
whether an old explanation is still true. Each port writes its own ad hoc script to get the count.

## Decision

1. **Scope.** qnx-parity is a host tool. It builds and runs an upstream test suite on a QNX 8.0 target over
   SSH, runs the same suite on Linux as a reference, compares the results test by test, and fails when a
   QNX-only failure has no written reason or when a reason has gone stale. Out of scope: a GUI, a web
   service, running QNX in CI or in the cloud, and performance numbers.
2. **License: Apache-2.0.** It carries an explicit patent grant and is compatible with the licenses common in
   the QNX open-source ports ecosystem. No code is copied from GPL projects; ideas from earlier port work
   are reimplemented from scratch.
3. **Python standard library only, Python >= 3.11** (`tomllib`). The tool must install on a fresh host with no
   package index. One package, `qnxparity/`; every source file stays at or under 300 lines (enforced by a test).
4. **Values live in files, not code.** Exit codes, target PATH, working folder, priority and step limits are
   read from `qnxparity/defaults.toml`; recipes and exception files are TOML.
5. **English only.** This is a developer tool with no end-user interface, aimed at an international audience;
   documentation, messages and examples are in English. This is a deliberate exception to bilingual output;
   the README carries a short Malay summary only.
6. **No timing data.** Parsers drop per-test durations and reports never contain them. Results committed
   under `examples/` carry outcomes and counts only, because the QNX license does not allow publishing
   benchmark results.
7. **CI runs host tests only.** CI never runs a QNX target; it checks committed QNX results against the
   exceptions file.

## Consequences

- Exit codes: `0` clean, `1` unexplained QNX-only failure, `2` stale exception (with `--strict`), `3` run
  error, `64` command-line misuse. Usage errors are kept apart from result codes so CI never mistakes a typo
  for a parity verdict (details in a later ADR).
- Adding a third-party dependency requires a new ADR that supersedes point 3.

## Rollback

Revert the commit; the repository has no deployed component.
