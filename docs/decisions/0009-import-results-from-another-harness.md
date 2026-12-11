# 0009: `import` records results from another test harness

Status: accepted · 2026-12-12

## Context

Some ports already run the upstream suite on the QNX target with their own scripts, because the run needs
things a generic recipe cannot do safely: a service installed under a system folder, patches applied in a
particular order, or a lab machine that only its owner may change. Running the suite again through `run`
would mean touching that installation. Those ports still produce standard result files (JUnit XML from
pytest, TAP, automake `.trs`) and would gain from the comparison, the exceptions file and the CI gate.

## Decision

1. `qnx-parity import <folder> --side qnx|linux --format junit|tap|trs --fingerprint <file> <result files>`
   writes `<folder>/qnx` (or `linux`) in the same layout that `run` writes, so `compare`, `explain` and
   `check` read it unchanged.
2. Every result file goes through the same `[normalise]` patterns as a `run` result: durations,
   timestamps and `hostname="…"` are replaced before anything is written. `--strip <prefix>` removes
   absolute path prefixes of the other harness's working folder. The QNX license terms do not allow
   publishing benchmark results, and imported files are the ones most likely to carry timings.
3. The fingerprint is required and must contain a line starting with an operating system name from
   `[import] uname_prefixes` (`uname -a` output). That line is moved to the top, because the report header
   shows the first line, and its machine name is replaced with the same placeholder `run` uses for that
   side (`[import] kind` → `[target] hostname`). Other lines (upstream revision, interpreter and test
   runner versions) are kept as given.
4. Each file is parsed with the named format after cleaning. A file that does not parse, or parses to
   no results, rejects the whole import; two files with the same name are rejected too.
5. `run.json` records `"imported": true`, the recipe name, the upstream revision and a free-text
   `source` (for example "the QNX port's own target run, patches applied"), so a reader can tell an
   imported run from one this tool drove.
6. The run is written into a staging folder and renamed at the end. An existing run folder is kept
   unless `--force` is given, so a typo cannot replace committed evidence.

Exit codes: a missing input file or an existing folder without `--force` is a usage error; content that
cannot be accepted (fingerprint, format, duplicate names) is `error`. Both leave no folder behind.

## Consequences

The tool cannot vouch that an imported run used the pinned revision or that the target did not change
mid-run; the fingerprint and `source` text say what the other harness reported, and `check` treats them
like any other committed evidence. Undoing this is local to `qnxparity/importer.py`, its entry in
`qnxparity/cli.py` and the `[import]` table.
