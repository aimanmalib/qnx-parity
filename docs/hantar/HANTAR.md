# Submission text: qnx-parity

## How to use this file

This is the text for the QNX Global Hackathon form on Devpost, one section per form field, for the
Developer Tooling & Host Tools category. Copy each field as it is. The description is the part between the
two comment markers in "About the project". Every count in it comes from the committed results under
`examples/`, and `tests/test_hantar.py` recomputes them, so a stale number fails the host tests.

## Project name

qnx-parity

## Tagline

Run an upstream test suite on QNX 8.0 and on Linux, compare test by test, and require a written reason for every QNX-only failure.

## Category

Developer Tooling & Host Tools. Bonus prize this entry fits: Best Codelab / Tutorial.

## Links

- Repository: https://github.com/aimanmalib/qnx-parity
- Tutorial (codelab): https://github.com/aimanmalib/qnx-parity/blob/main/docs/tutorial.md
- Results on QNX 8.0 and Linux: https://github.com/aimanmalib/qnx-parity/blob/main/examples/README.md
- Parity report (one HTML page): https://aimanmalib.github.io/qnx-parity/parity-report.html
- Video (131 s, YouTube): https://youtu.be/ccCq7MljCbs
  The video was recorded with three suites and 771 tests. The repository now has six suites and 1465 tests.

## About the project

<!-- huraian mula -->
## Inspiration

When a library is ported to QNX 8.0, its upstream test suite usually ends up as one line: "X of Y tests pass".
It hides which failures also happen on Linux, which are real platform differences, and whether last
month's explanation is still true. I wanted one tool that keeps those answers in the repository.

## What it does

qnx-parity runs a project's own test suite on a QNX 8.0 target over SSH, runs the same suite on Linux as
the reference, and compares the two results test by test: pass on both, fail on both, fail
only on QNX, and three rarer classes.

A test that fails only on QNX needs an entry in `exceptions.toml` with a class and a written reason.
`explain --draft` writes the empty entries; they keep the check failing until a person fills in the reason.
With `--strict`, a reason that no longer matches anything also fails. `check` works on committed results
with no QNX target, so CI can turn a pull request red when it adds an unexplained failure.

Six upstream suites run on QNX 8.0 and Linux from the same pinned commit: cJSON (CTest), GoogleTest
(its own XML reports), more-itertools (pytest), filelock and h11 (pytest; two Python packages that the
qnx-ports project packages for QNX), and the pytest suites of OpenPLC Runtime v4, whose QNX side is a real
port's own target run, recorded with `qnx-parity import`. That is 1465 tests: 1440 pass or are
skipped on both systems (1403 pass, 37 are skipped on both), 22 fail on both (upstream baselines that
fail on Linux too), and 3 fail only on QNX, each with its reason written down. None is left unexplained.
The video was recorded with three suites and 771 tests. The repository now has six suites and 1465 tests.

One QNX-only failure is a cJSON test that recurses deeper than the main-thread stack a QNX 8.0 process
starts with. Two are in OpenPLC: `/proc/<pid>/exe` is `/proc/<pid>/exefile` on QNX, and the target image
refuses a symbolic link under `/tmp` (`examples/openplc-runtime/exceptions.toml`).

## How I built it

Python 3.11 or newer, standard library only. A recipe is a small TOML file: pinned upstream commit, build
steps, test command and result format (JUnit XML, TAP or automake `.trs`). It builds the upstream tree on
the target with no patches and no root access. The host tests use a fake `ssh` program, so they need no
network and no QNX target.
The unit tests run in GitHub Actions on Python 3.11 and 3.13.

## QNX connection

- `qnxparity/targets/ssh.py` (`SshTarget.wrap()`): a non-interactive SSH session on the QNX quick-start
  target image starts without `/usr/bin` on the `PATH`, so every command runs with the tool's own `PATH`.
- `qnxparity/targets/base.py` (`Target.send()`, `Target.fetch()`): the target has no `rsync`, so sources and
  results move as `tar` streams over the SSH channel.
- `Target.fingerprint()`: with no `date` and no Linux boot id, a reboot during a run is detected from
  `uname -a` and `pidin info`, read before and after; a changed fingerprint makes the run invalid.
- `qnxparity/normalise.py` (`scrub()`): durations are removed before anything is written. QNX
  asks entries not to publish performance evaluations of QNX's own software (forum topic 45882).

## Challenges I ran into

Each of those gaps broke the first runner and now has a test. The cJSON crash looked like a QNX bug at first. Runs on both systems showed a stack size difference:
on Linux the same binary also crashes with a small stack, and on QNX the test passes with a lower recursion limit.

## Accomplishments that I'm proud of

The loop from red to green is short and honest: `check` fails, `explain --draft` writes an empty entry, a
person writes what they found, and `check` passes. An empty reason never turns it green.

## What I learned

A port's test report is mostly sorting failures, not counting them, and a Linux run of the same commit
answers half of the questions.

## What's next

More recipes from the QNX ports, an `aarch64` target, and `check` in port maintainers' own CI.

## Limitations

Tested only on the QNX 8.0 quick-start target image for x86_64 in QEMU. CI never runs a QNX target; QNX
results are committed as files. Upstream code is never patched.

## How it differs from other QNX test tools

qnx-porter ports a library and counts its own tests passing on QNX; setup-qnx runs a library's tests on QNX in CI. qnx-parity runs the same pinned suite on Linux too, asks why each test differs and wants a written reason for every QNX-only result, so a new gap can't hide under an old reason.

## How it meets the judging criteria

**Technological Implementation.** Five upstream suites built and run on QNX 8.0 (two in C and C++ with
its native clang, three in Python), plus a real port's own target run for OpenPLC, with results and
fingerprints committed and checked in CI on every push.

**Design.** One recipe file per suite, five commands (`run`, `import`, `compare`, `explain`, `check`) and exit codes
that a CI job can act on.

**Potential Impact.** Any project ported to QNX can keep its test differences, and the reasons for them, in
its own repository, and stop a pull request that adds a new one without a reason.

**Innovation.** The tool does not count failures. It requires a written reason for each one that only
happens on QNX, and it notices when a reason has gone stale.
<!-- huraian akhir -->

## Built with

qnx, qnx-sdp-8.0, qemu, python, ssh, cmake, ctest, googletest, pytest, github-actions

## Build and run (form field: QNX version, target, toolchain)

```text
QNX SDP 8.0. Target: the QNX quick-start target image (QSTI) for x86_64, running in QEMU. Toolchain: the
target's native clang 22.1.8 (x86_64-pc-qnx) as cc and c++, CMake 4.4.2, GNU make 4.4.1, and Python 3.14
for the pytest suite; nothing is cross-compiled. Host: Python 3.11 or newer, git, ssh, tar, no third-party
packages. Steps: git clone https://github.com/aimanmalib/qnx-parity, add an SSH host alias for the target,
then python3 -m qnxparity run recipes/cjson.toml --target ssh:<alias>, the same with --target local, and
python3 -m qnxparity compare out/cjson. The README section "Build and run" and docs/tutorial.md list every command.
```

## How it meets the main technology requirement (form field, with files)

```text
It runs suites on QNX SDP 8.0 (QSTI x86_64 in QEMU), built on the target with its native clang. QNX-specific
files: qnxparity/targets/ssh.py (PATH for QNX SSH sessions), qnxparity/targets/base.py (tar transport, no
rsync; reboot detection with uname -a and pidin info), recipes/ (native QNX builds). Real QNX results are in
examples/*/qnx/, each with a fingerprint.txt that starts with "QNX qnx-target 8.0.0".
```

## Questions on the form that only I answer

- Financial or Preferential Support from the sponsor: my own answer, in my own words.
- The survey questions and eligibility checkboxes: my own answers.
- Submit: I press it myself.
