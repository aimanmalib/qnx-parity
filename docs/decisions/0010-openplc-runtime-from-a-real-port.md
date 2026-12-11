# 0010: `examples/openplc-runtime` compares a real QNX port with unpatched upstream on Linux

Status: accepted · 2026-12-12

## Context

The first three examples are libraries that build on QNX 8.0 without changes, so `run` can build them on
the target from a clean upstream tree. A tool for porting work should also be shown on a real port: one
that needed patches, runs a larger suite, and has QNX-only failures someone has to explain.

OpenPLC Runtime v4 has such a port. Its owner ran the upstream pytest suites on a QNX 8.0 target (the
quick-start target image in QEMU) at upstream `v4.3.2` (`9fb5e1a29b574806f5aea3a4e78202c7a5d658ee`) with
the port's patches applied, Python 3.14 and pytest 9.2, in two sessions (the core tree and the Python
plugin tree, OPC-UA left out because it is disabled on QNX). The run wrote standard JUnit XML. Repeating
it through `run` would mean rebuilding and reinstalling the runtime on a shared lab target under system
folders that only the port's own scripts may change.

## Decision

1. **QNX side: imported.** The two JUnit files of that target run are recorded with `qnx-parity import`
   (ADR 0009): durations, timestamps and host names removed, the port's working-folder prefixes stripped,
   `run.json` marked `"imported": true` with the source named as the port's own target run. The
   fingerprint holds the target's `uname -a` line with the host name replaced, the Python and pytest
   versions, the upstream commit and when the results were recorded.
2. **Linux side: run by a recipe, without the port's patches.** `recipes/openplc-runtime.toml` pins the
   same commit, installs upstream's requirements (the top-level file plus each Python plugin's, as
   upstream CI does) and a pinned pytest into a virtual environment, and runs the same two sessions with
   the same options. Anyone can repeat it from public sources; nothing from the port is needed. The port's
   own Linux reference run, made with the patches applied, has the same counts (468 of 489 applicable tests
   pass), so leaving the patches out does not move the reference.
3. **Python 3.14 on Linux too**, matching the target. The recipe reads `PYTHON` (default `python3`), so the
   interpreter is chosen when the run starts; the result was produced with `PYTHON` set to a 3.14 build.
4. **Reasons are written for this repository.** Each QNX-only failure is explained in our own words from
   the evidence in the result files and the target; no code or text of the port (GPL-3.0) is copied. The
   repository holds only the recipe, result data and the reasons.

## Result

505 tests: 466 pass and 16 are skipped on both, 21 fail on both (upstream failures at that commit),
2 fail only on QNX and both are explained (`port-gap`: the process lookup reads `/proc/<pid>/exe`, which QNX procfs names
`/proc/<pid>/exefile`; `environment`: a symbolic link cannot be created under `/tmp` on that target
image). `qnx-parity check examples/openplc-runtime --strict` exits 0.

## Consequences

- The example shows the tool on a port whose QNX run comes from another harness; `check` treats it like
  any other folder.
- The QNX side cannot be refreshed by `run`. A new port run is recorded again with `import --force`.
- Undo: delete `examples/openplc-runtime/` and `recipes/openplc-runtime.toml`; nothing else depends on them
  except the summary table and the submission counts, which unit tests recompute.
