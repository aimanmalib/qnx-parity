# 0004: Recipes, the SSH transport and run validity

Status: accepted · 2026-12-11

## Context

`run` must build an upstream project and run its tests on a QNX 8.0 target and on a Linux host, then leave
a run folder that `compare` reads. The QNX quick-start target (QSTI) differs from a typical Linux box in
ways that break naive scripts: a non-interactive SSH session starts with `PATH=/proc/boot:/system/bin`
(no `/usr/bin`, where `tar`, `make` and the native clang live), there is no file-sync tool and no `date`,
and lab targets are often shared, so one may be rebooted by someone else in the middle of a run.

## Decision

1. **Recipe = one TOML file** (`qnxparity/recipe.py`): `[source]` (`git` + `rev`, or a local `path`),
   `[build] steps`, `[test] command results format`, `[env]`, `[target] needs timeout_s`. `rev` must be a
   full 40-character commit id, because tags and branches can move. Unknown tables or keys are errors with
   the file name, so a typo never silently drops a setting.
2. **Sources are fetched on the host** (`qnxparity/source.py`) with `git fetch --depth 1 <url> <rev>`
   (falling back to a full fetch), checked against the pinned commit and cached per commit under
   `out/.sources/`. `GIT_*` variables are removed from git's environment so that a hook calling the tool
   cannot point it at another repository. The target needs no network access and both sides build the
   same tree.
3. **Transport = `tar` over the SSH channel** (`qnxparity/targets/base.py`): the tree is packed with
   Python's `tarfile` (no `.git`, owner ids zeroed) and unpacked with `tar -xf -` on the target; result
   files come back as `tar -cf -` and are unpacked on the host, refusing links and paths outside the run
   folder. Result globs are expanded by the target's `sh`.
4. **Every remote command sets its own PATH** (`[target] path` in `defaults.toml`) and is run with
   `exec sh -c`, whatever the login shell is (`qnxparity/targets/ssh.py`). Steps run under `nice`
   (`[target] nice`), as the SSH user, inside `--workdir` (default `$HOME/qnx-parity`); the tool never
   writes elsewhere and never asks for elevated rights. SSH runs with `BatchMode=yes`.
5. **Step limit.** Each step has a limit (`[target] step_timeout_s`, or `[target] timeout_s` in the recipe).
   The local process group is killed when it is exceeded and the run stops with `StepTimeout`. On an SSH
   target this closes the connection; a remote process that ignores the hang-up may outlive it, which the
   next run's clean working folder makes harmless.
6. **Fingerprint before and after** (`[fingerprint] commands`): `uname -a` plus a boot identity — Linux's
   `boot_id`, or the `BootTime` that `pidin info` prints on QNX 8.0, which has no `date`. Any change means
   the target was rebooted or replaced, and the run is discarded with `RunInvalid`. The host name in the
   fingerprint is replaced by `qnx-target` or `linux-host`, so committed results name nobody's machine.
7. **Results are not errors; broken runs are.** The test command's exit status is recorded in `run.json`
   only. A failed build step, a missing command (`needs`), no matching result file, a timeout or a changed
   fingerprint stop the run with exit code `3`. The run is written to a staging folder and replaces
   `out/<recipe>/<name>/` only when it succeeded; otherwise `<name>.failed.log` holds the log and the
   previous results stay.
8. **No durations on disk.** Result files and `log.txt` pass through `[normalise] patterns` (JUnit
   `time=`/`timestamp=`, TAP `time=`, `… sec`/`ms`/`µs` in logs), because the QNX license terms do not allow
   publishing benchmark results.
9. **Run folder names** default to `linux` (local) and `qnx` (SSH), so `compare out/<recipe>` works directly.

## Consequences

- The tests drive the real SSH code path through a stand-in `ssh` (`tests/fakessh/ssh`) that starts with
  the minimal QNX PATH, can simulate a reboot mid-run and an unreachable host. No QNX target or network is
  needed in CI.
- An SSH exit status of 255 is read as "cannot reach the target"; a test command that itself exits 255 is
  reported as a connection problem.
- `[env]` values are passed literally (no expansion of `$VAR`); recipes that need per-target settings can
  set them in their build commands.
