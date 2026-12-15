<p align="center"><img src="docs/media/logo.svg" width="112" height="112" alt="qnx-parity logo"></p>

<h1 align="center">qnx-parity</h1>

<p align="center"><img src="https://img.shields.io/badge/licence-Apache--2.0-101b18" alt="Licence: Apache-2.0"> <img src="https://img.shields.io/badge/python-3.11%2B%20stdlib%20only-101b18" alt="Python 3.11 or newer, standard library only"> <img src="https://img.shields.io/badge/target-QNX%208.0-e8a23a" alt="Target: QNX 8.0"></p>

<p align="center"><b>Upstream test suites on QNX 8.0, compared with Linux test by test</b> · <i>setiap ujian yang gagal di QNX mesti ada sebab bertulis</i><br>
▶︎ <a href="https://youtu.be/ccCq7MljCbs"><b>Demo video, 2 min 11 s</b></a><br>
<a href="#see-it-run">Terminal demo</a> · <a href="#build-and-run">Build and run</a> · <a href="docs/tutorial.md">Tutorial</a> · <a href="docs/deck.pdf">Slides (PDF)</a> · <a href="#qnx-connection">QNX connection</a> · <a href="#results-on-qnx-80">Results</a> · <a href="#limits">Limits</a> · <a href="#bahasa-melayu">Bahasa Melayu</a><br>
Built in Malaysia by <a href="https://aimanmalib.com">Aiman Malib</a> · <a href="https://sasateguh.com">Sasa Teguh</a> for the QNX Global Hackathon 2026</p>

One recipe file, 2 runs of the same upstream suite (QNX target and Linux reference), and a verdict that sorts every test into 1 of 6 parity classes.

<p align="center"><img src="docs/media/cli-help.svg" width="720" alt="Terminal output of qnx-parity --help listing the run, compare, explain, import and check commands"></p>

## Judges in 2 minutes

1. Watch the [demo video](https://youtu.be/ccCq7MljCbs) (2 min 11 s): one recipe, a QNX 8.0 run and a Linux run, and a verdict for every test. The video was recorded with three suites and 771 tests. The repository now has six suites and 1465 tests.
2. Run `python3 -m qnxparity check examples/*/ --strict` with Python 3.11 or newer. Exit 0 means every test that fails only on QNX in the six committed suites has a written reason.
3. Run `bash scripts/demo-explain.sh` to replay the explain loop on the real cJSON results: `check` fails, a reason is written, `check` passes.
4. Open the [parity report](https://aimanmalib.github.io/qnx-parity/parity-report.html) (one HTML page on GitHub Pages; [the same file in the repository](docs/report/parity-report.html) opens with no network) or read [Results on QNX 8.0](#results-on-qnx-80). Every count is generated from `examples/*/`, and every QNX fingerprint starts with `QNX qnx-target 8.0.0`.
5. Run `bash scripts/gerbang-ujian.sh` on any Linux machine for the host tests, with no network and no QNX target.

## Why

When a library is ported to QNX 8.0, its upstream test suite usually ends up summarised as one number
of the form "X of Y tests pass". That number hides the questions a maintainer actually needs answered.
Which of the failures also happen on Linux, so they are upstream issues and not QNX issues? Which ones
are real platform differences? Is the explanation someone wrote last month still true, or does that test
pass now? Today each port answers these questions with its own shell script that counts PASS and FAIL
lines, and the answers live in someone's head.

qnx-parity turns that work into one repeatable tool. It runs the suite on the QNX target over SSH, runs
the same suite on Linux as the reference, and compares the two results test by test. A test that fails
only on QNX must have a written reason in an exceptions file. The tool fails when a QNX-only failure has
no reason, and it can also fail when a reason has gone stale because the test now passes.

## How it works

1. **Recipe.** A small TOML file names the upstream repository and a pinned commit, the build steps, the
   test command, where the result files appear and which format they use.
2. **Run on the target.** The source is fetched on the host, streamed to the target with `tar` over `ssh`
   (QNX targets often have no `rsync`), built with the target's own toolchain and tested at low priority
   inside one working folder, with no root access. The tool sets its own `PATH`, because a non-interactive
   SSH session on QNX may start with a minimal one.
3. **Run the reference.** The same recipe runs on Linux.
4. **Compare.** Results from JUnit XML, TAP or automake `.trs` files are normalised to pass, fail, error or
   skip. Each test lands in one class: both pass (or both skip), both fail (an upstream baseline), fails only
   on QNX, passes only on QNX, missing on QNX, or missing on Linux.
5. **Explain.** Every QNX-only failure needs an entry with a class (upstream baseline, platform difference,
   port gap or environment) and a reason of at least one full sentence. `explain --draft` writes the empty
   entries for you; they keep failing until someone fills in the reason.
6. **Check in CI.** `check` verifies committed results against the exceptions file without any QNX target,
   so a pull request that adds an unexplained failure turns red ([CI gate](docs/ci.md)).

Each run also records a target fingerprint before and after. If the target reboots or changes in the
middle of a run, which happens on shared lab machines, the run is marked invalid instead of compared.

A port that already runs its tests with its own scripts can skip step 2: `qnx-parity import <folder>
--side qnx --format junit --fingerprint <file> <result files>` records those files as a run folder, with
durations, timestamps and the machine name removed, and `"imported": true` in `run.json`. The fingerprint
must contain the target's `uname -a` line ([ADR 0009](docs/decisions/0009-import-results-from-another-harness.md)).

## How it differs from other QNX test tools

qnx-porter ports a library to QNX and counts how many of its own tests pass there. setup-qnx runs a library's own tests on QNX in CI and tells you if they pass. qnx-parity asks a narrower question: it runs the same pinned suite on Linux too, then asks which tests behave differently on QNX, and why. Every difference needs a written reason in exceptions.toml. With --strict, a reason that no longer matches any difference fails the check. A port's known gaps stay on record, and a new gap can't hide under an old reason. qnx-porter writes JUnit XML and `qnx-parity import` reads JUnit XML, so the two could work together; that has not been tried yet.

## QNX connection

qnx-parity is a host tool whose whole job is testing software for QNX 8.0. These are the parts that
exist because of QNX, with the files and functions to look at:

| What | Where |
|---|---|
| Reaching a QNX 8.0 target over SSH as an ordinary user. A non-interactive session on the QNX quick-start target image starts with `PATH=/proc/boot:/system/bin`, without `/usr/bin`, so every command is wrapped with the tool's own `PATH`. | `SshTarget.wrap()` and `SshTarget.shell()` in [`qnxparity/targets/ssh.py`](qnxparity/targets/ssh.py); `[target] path` in [`qnxparity/defaults.toml`](qnxparity/defaults.toml) |
| Moving sources and results without `rsync`, which the target does not have: `tar` streams over the SSH channel, into one working folder, with no root access. | `Target.send()`, `Target.matches()` and `Target.fetch()` in [`qnxparity/targets/base.py`](qnxparity/targets/base.py) |
| Detecting a reboot in the middle of a run on a QNX target, which has no `date` and no Linux boot id: `uname -a` plus the `BootTime` line of `pidin info`, read before and after. | `[fingerprint] commands` in [`qnxparity/defaults.toml`](qnxparity/defaults.toml); `Target.fingerprint()` and `RunInvalid` in [`qnxparity/targets/base.py`](qnxparity/targets/base.py) |
| Building upstream code on the target with the native QNX clang toolchain, with each recipe's build options chosen so both systems build the same tree without patches. | [`recipes/`](recipes/), with the reasons in [ADR 0005](docs/decisions/0005-first-upstream-recipe-cjson.md) and [ADR 0006](docs/decisions/0006-second-and-third-recipes.md) |
| Real output from QNX 8.0: result files and the target fingerprint, which starts with `QNX qnx-target 8.0.0`. | `examples/*/qnx/` (for example [`examples/cjson/qnx/fingerprint.txt`](examples/cjson/qnx/fingerprint.txt)) |
| Keeping durations out of everything the tool writes. QNX asks entries not to publish performance evaluations of QNX's own software (hackathon forum topic 45882), and a test duration on a target is partly a figure about QNX. | `[normalise] patterns` in [`qnxparity/defaults.toml`](qnxparity/defaults.toml); `scrub()` in [`qnxparity/normalise.py`](qnxparity/normalise.py) |

## Results on QNX 8.0

Six upstream suites, run on a QNX 8.0 target and on Linux from the same pinned commit. filelock and h11 are
Python packages that the QNX open-source ports project ([qnx-ports/aports](https://github.com/qnx-ports/aports))
packages for QNX, pinned at the version its build recipe uses. For
openplc-runtime the QNX side is a real port's own target run, recorded with `qnx-parity import`
([examples/README.md](examples/README.md)). The table is
generated from the committed results by `python3 scripts/examples_table.py --write`, and a unit test fails
if it goes out of date.

<p align="center"><a href="docs/report/parity-report.html"><img src="docs/media/parity-report.png" width="720" alt="The parity report: 1465 tests from six upstream suites, with a table of how many pass on both systems, fail on both, or fail only on QNX with a reason"></a></p>

One page holds the same results, [published on GitHub Pages](https://aimanmalib.github.io/qnx-parity/parity-report.html) from [`docs/report/parity-report.html`](docs/report/parity-report.html): every test with its
Linux result, QNX result, class and reason, in English or Bahasa Melayu. It is a single file with no outside resources, built by
`python3 scripts/parity_report.py --write`; download it and open it in any browser.

<!-- table:begin -->
| Recipe | Upstream commit | Results | Tests | Pass or skip on both | Fail on both (upstream baseline) | QNX-only, explained | Unexplained |
|---|---|---|---:|---:|---:|---:|---:|
| [cjson](examples/cjson/REPORT.md) | [`c859b25`](https://github.com/DaveGamble/cJSON/tree/c859b25da02955fef659d658b8f324b5cde87be3) | junit (1 file) | 22 | 21 | 0 | 1 | 0 |
| [filelock](examples/filelock/REPORT.md) | [`129a1ef`](https://github.com/tox-dev/filelock/tree/129a1efb6a0e1c40ff7c0b094db1b888fcb46d93) | junit (1 file) | 111 | 111 | 0 | 0 | 0 |
| [googletest](examples/googletest/REPORT.md) | [`52eb810`](https://github.com/google/googletest/tree/52eb8108c5bdec04579160ae17225d66034bd723) | junit (10 files) | 53 | 52 | 1 | 0 | 0 |
| [h11](examples/h11/REPORT.md) | [`1c5b075`](https://github.com/python-hyper/h11/tree/1c5b07581f058886c8bdd87adababd7d959dc7ca) | junit (1 file) | 78 | 78 | 0 | 0 | 0 |
| [more-itertools](examples/more-itertools/REPORT.md) | [`8c1a6ef`](https://github.com/more-itertools/more-itertools/tree/8c1a6ef241b51ff055e89219f050ccf4f15f37f6) | junit (1 file) | 696 | 696 | 0 | 0 | 0 |
| [openplc-runtime](examples/openplc-runtime/REPORT.md) | [`9fb5e1a`](https://github.com/Autonomy-Logic/openplc-runtime/tree/9fb5e1a29b574806f5aea3a4e78202c7a5d658ee) | junit (2 files); QNX side imported | 505 | 482 | 21 | 2 | 0 |
<!-- table:end -->

Three tests fail only on QNX, and each has its reason written down. One is a cJSON test that recurses deeper
than the main-thread stack a QNX 8.0 process starts with. The evidence from both systems is in
[`examples/cjson/exceptions.toml`](examples/cjson/exceptions.toml), and the [tutorial](docs/tutorial.md) walks
through finding it. The other two are in OpenPLC: one test looks up processes through `/proc/<pid>/exe`, which
QNX procfs calls `/proc/<pid>/exefile` (a gap in the port), and one creates a symbolic link under `/tmp`, which
the target image's file-system layout refuses ([`examples/openplc-runtime/exceptions.toml`](examples/openplc-runtime/exceptions.toml)).
filelock and h11 behave the same on both systems.

<p align="center"><img src="docs/media/check-examples.svg" width="600" alt="Terminal: qnx-parity check over the six committed example folders, each with no unexplained difference, exit 0"></p>

## Status

Done: the command-line skeleton, the packaged defaults and exit codes, the host test gate, the result
parsers for JUnit XML, TAP and automake `.trs` (see [Result formats](#result-formats)), the comparison
engine with exceptions and reports (`compare`, `explain`, `check`; see [Exceptions](#exceptions)), the
recipe format with the local and SSH runners (`run`; see [Recipes](#recipes)), `import` for results from
another test harness, six upstream recipes (cJSON, GoogleTest, more-itertools, filelock and h11 from qnx-ports,
and OpenPLC Runtime v4 from a real QNX port) with real QNX 8.0 and Linux results committed under
[`examples/`](examples/README.md), and the `check` gate that CI runs on those committed results
([docs/ci.md](docs/ci.md)), a step-by-step [tutorial](docs/tutorial.md) built on the real cJSON run, and a
demo video recorded from one real QNX 8.0 and Linux terminal session ([`video/`](video/)).
Next: more recipes from QNX open-source ports, and an `aarch64` target.

## Recipes

```toml
name = "cjson"                       # optional, defaults to the file name
[source]
git = "https://github.com/example/project.git"
rev = "0123456789abcdef0123456789abcdef01234567"   # a full commit sha: tags and branches can move
[build]
steps = ["cmake -S . -B build", "cmake --build build"]
[test]
command = "cd build && ctest --output-junit ctest.xml"
results = ["build/ctest.xml"]        # globs, relative to the source folder
format = "junit"                     # optional: junit | tap | trs
[env]
CFLAGS = "-O1"
[target]
needs = ["cmake", "make"]            # checked on the target before anything is sent
timeout_s = 600                      # optional limit for each step
```

```sh
qnx-parity run recipes/cjson.toml --target ssh:qnx-target --ssh-config ssh_config   # writes out/cjson/qnx/
qnx-parity run recipes/cjson.toml --target local                                    # writes out/cjson/linux/
qnx-parity compare out/cjson
```

`qnx-target` is a host alias in your SSH client configuration (`--ssh-config` is optional). The source is
fetched once on the host and cached per commit, so the target needs no network access and both sides build
the same tree. A run writes `results/`, `fingerprint.txt`, `run.json` and `log.txt`, with test durations
removed from every file and the machine's host name replaced by `qnx-target` or `linux-host`. Failing tests
are results, not errors; a failed build step, a step over its time limit, a missing command, no result
files or a changed fingerprint stop the run with exit code `3` and a `<name>.failed.log`, and the previous
run folder is left as it was. The transport rules are in
[ADR 0004](docs/decisions/0004-recipes-and-ssh-transport.md).

## Exceptions

```toml
[[exception]]
match = "suite::test_name"           # an exact test id, or a glob such as "suite::test_mmap_*"
class = "platform-difference"        # upstream-baseline | platform-difference | port-gap | environment
reason = "What fails on QNX, why, and why that is acceptable, in full sentences."
link = "https://example.org/issue/42"   # optional
```

`qnx-parity explain <folder> --draft` appends one empty entry for each test that fails or is missing only on
QNX, with the outcome on both sides and the first failure line as a comment. An empty class or a reason
shorter than 20 characters explains nothing, so `check` keeps failing until a person writes the reason. An
entry that no longer explains anything (the test passes again) is reported as stale and fails with
`--strict`. `compare` writes the report as Markdown (default), JSON or JUnit XML. The rules are in
[ADR 0003](docs/decisions/0003-comparison-exceptions-exit-codes.md).

## Result formats

| Format | Written by | Read as |
|---|---|---|
| JUnit XML | pytest `--junitxml` (xunit1 and xunit2), `ctest --output-junit`, googletest `--gtest_output=xml` | one result per `<testcase>`, id `classname::name` |
| TAP 13 / 14 | Perl `Test::More`, `node --test --test-reporter=tap`, any TAP producer | one result per test point, subtests as `parent::child` |
| automake `.trs` | `make check` with the parallel test harness | one result per script, `script#n` for TAP-driver files |

Every result becomes `pass`, `fail`, `error` or `skip`, with no duration. A few rules matter when the same
suite runs on two systems, and each is covered by a test on real runner output in `tests/fixtures/`:

- A suite that stops early counts. A TAP plan that does not match the points seen, or a `Bail out!`, adds an
  `error` result, so a crash on QNX is not mistaken for a shorter suite.
- ctest reports a test whose executable is missing as skipped in its JUnit file but as failed on screen; it is
  read as `error`. A test with `status="disabled"` is a skip, not a pass.
- An expected failure (`xfail`, TAP `# TODO`, automake `XFAIL`) is a skip; automake `XPASS` is a failure.
- The same id twice in one file (pytest reports a teardown error as a second test case) keeps the most severe
  outcome.
- XML files that declare entities are refused, because result files come from another machine.

These mappings live in `qnxparity/defaults.toml`, not in code. Decision record:
[0002](docs/decisions/0002-result-model-and-parsers.md).

## Build and run

**Host.** Python 3.11 or newer on Linux or macOS, plus `git`, `ssh` and `tar` for target runs, and whatever
each recipe builds with for the Linux reference (`cmake`, `make` and a C/C++ compiler for the C and C++
examples). There are no third-party Python packages.

**QNX target used for the committed results.** QNX Software Development Platform 8.0, quick-start target
image (QSTI) for x86_64, running in QEMU with KVM. Everything is built on the target with its native
toolchain: clang 22.1.8 (`x86_64-pc-qnx`) as `cc` and `c++`, CMake 4.4.2, GNU make 4.4.1 and Python 3.14
for the pytest suite. The tool logs in as an ordinary user with an SSH key; it needs no root access and
installs nothing outside its working folder (`$HOME/qnx-parity` on the target).

**Linux reference.** x86_64 Ubuntu (kernel 6.8), with the host's own compilers and Python 3.14 for the
pytest suite.

### Quick start

```sh
git clone https://github.com/aimanmalib/qnx-parity.git
cd qnx-parity
python3 -m qnxparity --help
bash scripts/gerbang-ujian.sh
```

`pip install .` also works and puts a `qnx-parity` command on your `PATH`.

Exit codes are part of the interface: `0` means no unexplained difference, `1` means a QNX-only failure
has no reason, `2` means an exception is stale (with `--strict`), `3` means the run itself failed, and
`64` means the command line was wrong. The values live in [`qnxparity/defaults.toml`](qnxparity/defaults.toml).

## See it run

The explain loop on the real cJSON results, with the written reason removed first: `check` fails, `explain --draft`
writes an empty entry, a person writes the reason, and `check` passes.

<p align="center"><img src="docs/media/explain-loop.svg" width="760" alt="Terminal: check fails with exit 1, explain --draft writes an empty entry, the reason is written, and check passes with exit 0"></p>

<p align="center"><img src="docs/media/host-gate.svg" width="560" alt="Terminal output of the host unit tests: every test passes, with no network and no QNX target"></p>

All terminal images are produced from real command output by [`scripts/term_svg.py`](scripts/term_svg.py),
which drops any per-test durations before writing the image:

```sh
python3 scripts/term_svg.py docs/media/cli-help.svg --title "qnx-parity --help" --show "qnx-parity --help" -- python3 -m qnxparity --help
python3 scripts/term_svg.py docs/media/host-gate.svg --title "host tests: no network, no QNX target" \
  --show "python3 -m unittest discover -s tests -v" --strip ' \(tests\.[^)]*\)' --tail 18 -- python3 -m unittest discover -s tests -t . -v
python3 scripts/term_svg.py docs/media/explain-loop.svg --title "the explain loop on real cJSON results" \
  --show "bash scripts/demo-explain.sh" -- bash scripts/demo-explain.sh
python3 scripts/term_svg.py docs/media/check-examples.svg --title "parity gate over committed QNX 8.0 results" \
  --show "qnx-parity check examples/*/ --strict" -- bash -c 'python3 -m qnxparity check examples/*/ --strict'
```

## Tests

The host tests use only the standard library `unittest` module. They need no network and no QNX target;
the SSH runner is tested against a fake `ssh` program. The same gate runs locally and in GitHub Actions on
Python 3.11 and 3.13. Policy tests keep the package on the standard library, keep every source file at or
under 300 lines, and make sure the code never calls `sudo` or `rsync`.

## Limits

- No timing figures. Parsers discard per-test durations and reports never contain them. QNX asks entries
  not to publish performance evaluations of QNX's own software (forum topic 45882), and a test duration on
  a target is partly a figure about QNX. Counts of passing and failing tests are kept.
- CI never runs a QNX target. QNX results come from your own target and are committed as files.
- The tool does not patch upstream code. A suite that does not build on QNX without changes is out of scope
  for a recipe until the port itself is fixed.
- One target at a time. There is no scheduler or dashboard.

Design decisions are recorded in [`docs/decisions/`](docs/decisions/).

## Bahasa Melayu

qnx-parity menjalankan suite ujian huluan di sasaran QNX 8.0 melalui SSH dan di Linux sebagai rujukan,
kemudian membanding keputusan ujian demi ujian. Setiap ujian yang gagal hanya di QNX mesti ada sebab
bertulis dalam fail pengecualian; alat ini gagal bila ada perbezaan tanpa sebab. Dokumentasi penuh dalam
bahasa Inggeris.
Laporan pariti satu fail ([di GitHub Pages](https://aimanmalib.github.io/qnx-parity/parity-report.html) atau [`docs/report/parity-report.html`](docs/report/parity-report.html)) boleh dibaca dalam
Bahasa Melayu melalui suis bahasa di bahagian atasnya.

## Work with Sasa Teguh

I built this project. I run [Sasa Teguh](https://sasateguh.com), a studio in Malaysia that builds websites found on Google and in AI answers, and sets up systems like this one for businesses.

[Book a call](https://sasateguh.com/book) · hello@sasateguh.com · [More from Sasa Teguh](https://github.com/sasateguh)

## License

Apache License 2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
