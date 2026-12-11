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
- Video (131 s, YouTube): the link is added here when the video is uploaded.

## About the project

<!-- huraian mula -->
## Inspiration

When a library is ported to QNX 8.0, its upstream test suite usually ends up as one line: "X of Y tests pass".
That line hides what a maintainer needs to know. Which failures also happen on Linux, so they are upstream
issues? Which ones are real platform differences? Is the explanation someone wrote last month still true?
Each port answers these questions with its own shell script that counts PASS and FAIL lines, and the
answers stay in someone's head. I wanted one tool that keeps them in the repository.

## What it does

qnx-parity runs a project's own test suite on a QNX 8.0 target over SSH, runs the same suite on Linux as
the reference, and compares the two results test by test. Every test lands in one of six classes: pass on
both, fail on both (an upstream baseline), fail only on QNX, pass only on QNX, missing on QNX, or missing
on Linux.

A test that fails only on QNX needs an entry in `exceptions.toml` with a class and a written reason.
`explain --draft` writes the empty entries; they keep the check failing until a person fills in the reason.
With `--strict`, a reason that no longer matches anything, because the test passes now, also fails.
`check` works on committed results with no QNX target, so CI can turn a pull request red when it adds an
unexplained failure.

Six upstream suites run on QNX 8.0 and Linux from the same pinned commit: cJSON (CTest), GoogleTest
(its own XML reports), more-itertools (pytest), filelock and h11 (pytest; two Python packages that the
qnx-ports project packages for QNX), and the pytest suites of OpenPLC Runtime v4, whose QNX side is a real
port's own target run, recorded with `qnx-parity import`. That is 1465 tests: 1440 pass or are
skipped on both systems (1403 pass, 37 are skipped on both), 22 fail on both (upstream baselines that
fail on Linux too), and 3 fail only on QNX, each with its reason written down. None is left unexplained.

One QNX-only failure is a cJSON test that recurses deeper than the main-thread stack a QNX 8.0 process
starts with. The reason in `examples/cjson/exceptions.toml` records the evidence from both systems, and the
tutorial walks through finding it. The other two are in OpenPLC: one test looks up processes through
`/proc/<pid>/exe`, which QNX procfs calls `/proc/<pid>/exefile` (a gap in the port), and one creates a
symbolic link under `/tmp`, which the target image's file-system layout refuses
(`examples/openplc-runtime/exceptions.toml`).

## How I built it

Python 3.11 or newer, standard library only: `tomllib` for recipes and exceptions, `xml.etree` for JUnit
XML, `subprocess` for `ssh`, `tar` and `git`. A recipe is a small TOML file: upstream repository and pinned
commit, build steps, test command, where the result files appear, and their format (JUnit XML, TAP or
automake `.trs`). The source is fetched on the host and streamed to the target with `tar` over `ssh`. It is
built with the target's own clang and tested at low priority inside one working folder, as an ordinary
user with no root access.

The host tests use `unittest` with a fake `ssh` program, so they need no network and no QNX target.
The unit tests run in GitHub Actions on Python 3.11 and 3.13. Both jobs are green on commit `168b923`.

## QNX connection

qnx-parity is a host tool whose whole job is testing software for QNX 8.0. The parts that exist because of QNX:

- `qnxparity/targets/ssh.py` (`SshTarget.wrap()`, `SshTarget.shell()`): a non-interactive SSH session on the
  QNX quick-start target image starts with `PATH=/proc/boot:/system/bin`, without `/usr/bin`, so every command
  runs with the tool's own `PATH`.
- `qnxparity/targets/base.py` (`Target.send()`, `Target.fetch()`): the target has no `rsync`, so sources and
  results move as `tar` streams over the SSH channel.
- `qnxparity/defaults.toml` `[fingerprint]` and `Target.fingerprint()`: the target has no `date` and no Linux
  boot id, so a reboot in the middle of a run is detected from `uname -a` and the `BootTime` line of
  `pidin info`, read before and after. A changed fingerprint makes the run invalid instead of compared.
- `recipes/`: each recipe builds the upstream tree on the target, with no patches: C and C++ with the native
  QNX clang, Python packages in a virtual environment.
  The OpenPLC recipe is the Linux reference; its QNX side comes from the port's own run (`qnx-parity import`).
- `examples/*/qnx/fingerprint.txt`: every committed QNX result starts with `QNX qnx-target 8.0.0`.
- `qnxparity/normalise.py` (`scrub()`): test durations are removed before anything is written, because the
  QNX license does not allow publishing benchmark results.

## Challenges I ran into

The target's SSH sessions start without `/usr/bin` on the `PATH`, and the target has no `rsync` and no `date`.
Each of these broke the first version of the runner, and each now has a test against the fake `ssh`. The
cJSON crash looked like a QNX bug at first. It took runs on both systems to show that it is a stack size
difference: on Linux the same binary also crashes with a small stack, and on QNX the test passes when the
recursion limit is lower.

## Accomplishments that I'm proud of

The loop from a red check to a green one is short and honest. `check` fails, `explain --draft` writes an
empty entry, a person writes what they found, and `check` passes. Nobody can make it green by leaving the
reason empty.

## What I learned

Most of the work in a port's test report is sorting failures, not counting them. A Linux run of the same
commit answers half of the questions for free.

## What's next

More recipes from the QNX open-source ports, TAP-based suites, and an `aarch64` QNX target. I would also like
port maintainers to keep `examples/`-style results in their own repositories and run `check` in their CI.

## Limitations

- Tested on the QNX 8.0 quick-start target image for x86_64 in QEMU. No other board or architecture is claimed.
- No timing figures: the tool removes durations, and I publish none.
- CI never runs a QNX target. QNX results come from your own target and are committed as files.
- The tool does not patch upstream code. A suite that does not build on QNX without changes waits for the port.

## How it differs from other QNX test tools

setup-qnx runs a library's own tests on QNX in CI and tells you if they pass. qnx-parity asks a narrower question: which tests behave differently on QNX than on Linux, and why. Every difference needs a written reason in exceptions.toml. With --strict, a reason that no longer matches any difference fails the check. A port's known gaps stay on record, and a new gap can't hide under an old reason.

## How it meets the judging criteria

**Technological Implementation.** Real runs on QNX 8.0: five upstream suites built and run on the target
(two in C and C++ with its native clang, three in Python), plus a real port's own target run imported for OpenPLC, results and target fingerprints committed, checked in CI on every push.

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
