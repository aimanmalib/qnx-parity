# 0007: `check` as the CI gate on committed results

Status: accepted · 2026-12-11

## Context

Hosted CI has no QNX target (and the QNX license does not allow putting the SDP there), so the only
evidence CI can judge is result files that someone committed after a real run. A port usually keeps
several recipes, and CI test-report tools read one JUnit file per job.

## Decision

1. `check` accepts any number of example folders (`check examples/*/`). With one folder its output is
   unchanged; with several it prints one summary per folder and a total line, `--format junit` writes
   `<testsuites>` with one `<testsuite>` per folder, and `--format json` wraps the per-folder reports.
2. The exit code of a multi-folder check is the first code in `[check] exit_order` (error, unexplained,
   stale, ok) that any folder returned. An unreadable folder must never be hidden by a clean one, and an
   unexplained failure matters more than a stale entry.
3. `check` requires `fingerprint.txt` on both runs (`[check] require_fingerprint`). `compare` does not:
   it is a report a person reads, while `check` is the gate that accepts results as evidence.
4. A folder that cannot be loaded becomes a JUnit `<error>` test case, so the report file is still written
   and shows which folder broke.
5. `.github/workflows/ci.yml` runs the gate on `examples/` and keeps the JUnit file as an artifact.
   `docs/ci.md` shows a port project how to do the same with its own results.

## Consequences

`--linux`, `--qnx` and `--exceptions` only make sense for one folder; with several they are a usage
error. Undoing this is local to `qnxparity/check.py` and the `[check]` table.
