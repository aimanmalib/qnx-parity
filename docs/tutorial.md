# Tutorial: prove an upstream test suite on QNX 8.0, test by test

This codelab teaches you how to run an open-source project's own test suite on a QNX 8.0 target, run the
same suite on Linux as the reference, and turn the difference into a short list of written, checked
reasons that a CI job keeps honest. Every command and output below comes from the real cJSON run committed
in [`examples/cjson/`](../examples/cjson/).

**What you will build:** a recipe for cJSON, two result folders (`qnx/` and `linux/`), an
`exceptions.toml` that explains the one QNX-only failure, and a CI gate that fails if a new unexplained
failure appears.

**What you will learn:**

1. How to describe an upstream suite as a recipe.
2. How qnx-parity reaches a QNX 8.0 target over SSH and builds there with the native toolchain.
3. How to read a parity report and its six classes.
4. How to investigate a QNX-only failure and write a reason that holds up.
5. How to keep committed results honest in CI without a QNX target.

## 1. What you need

| Where | What | Used for |
|---|---|---|
| Host | Linux or macOS, Python 3.11 or newer, `git`, `ssh`, `tar` | running qnx-parity, fetching sources, the Linux reference run |
| Host | `cmake`, `make`, a C compiler | building cJSON for the Linux reference |
| Target | QNX SDP 8.0 quick-start target image (QSTI), x86_64, here running in QEMU | the QNX run |
| Target | the QSTI's native toolchain: clang 22.1.8 (`x86_64-pc-qnx`) as `cc`, cmake, GNU make | building cJSON on QNX |
| Target | an ordinary user account you can reach with an SSH key | qnx-parity never needs root |

Get the tool and check that it works. No packages are installed from the network:

```sh
git clone https://github.com/aimanmalib/qnx-parity.git
cd qnx-parity
python3 -m qnxparity --help
```

The steps below call the tool as `qnx-parity`. Without `pip install`, make that name run the module from
this checkout:

```sh
alias qnx-parity='python3 -m qnxparity'
```

## 2. Point qnx-parity at your target

qnx-parity talks to the target through your normal SSH client, by host alias. Put the alias in an SSH
client configuration file of your own (outside the repository; it is not committed):

```sshconfig
Host qnx-target
    HostName 127.0.0.1
    Port 2222
    User qnxuser
    IdentityFile ~/.ssh/qnx-target
```

Check that a non-interactive command works:

```sh
ssh -F ssh_config qnx-target uname -a
# QNX qnx-target 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64
```

Three things about a QNX 8.0 target shape how the tool works, and you do not have to handle any of them
yourself ([`qnxparity/targets/ssh.py`](../qnxparity/targets/ssh.py)):

- A non-interactive SSH session on the QSTI starts with `PATH=/proc/boot:/system/bin`, which lacks
  `/usr/bin`, where `tar`, `make` and `cc` live. `SshTarget.wrap()` sets the `PATH` from
  `[target] path` in [`qnxparity/defaults.toml`](../qnxparity/defaults.toml) before every command.
- There is no `rsync`. The source goes in and the results come back as `tar` streams over the SSH channel
  (`Target.send()` and `Target.fetch()` in [`qnxparity/targets/base.py`](../qnxparity/targets/base.py)).
- There is no `date` and no Linux boot id. The run fingerprint uses `uname -a` and the `BootTime` line of
  `pidin info`, read before and after the run. If the target reboots in the middle, the run is refused
  instead of compared.

## 3. Write the recipe

A recipe pins the upstream source to a full commit and says how to build and test it. This is the real
[`recipes/cjson.toml`](../recipes/cjson.toml):

```toml
name = "cjson"

[source]
git = "https://github.com/DaveGamble/cJSON"
rev = "c859b25da02955fef659d658b8f324b5cde87be3"   # tag v1.7.19

[build]
steps = [
  "cmake -S . -B build -DENABLE_CJSON_TEST=ON -DENABLE_CJSON_UTILS=ON -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DENABLE_CUSTOM_COMPILER_FLAGS=OFF",
  "cmake --build build",
]

[test]
command = "cd build && ctest --output-junit ctest.xml"
results = ["build/ctest.xml"]
format = "junit"

[target]
needs = ["cmake", "ctest", "make", "cc"]
```

Choices worth copying:

- **Use a commit sha, not a tag.** Tags can move; both sides must build the same tree.
- **Ask the suite for a machine-readable report.** `ctest --output-junit`, pytest `--junitxml` and
  GoogleTest `--gtest_output=xml` all work; TAP and automake `.trs` files are read too.
- **Use the same options on both sides, and no patches.** With its default flags cJSON compiles as C89, and
  the build stops on QNX 8.0 because `<stdlib.h>` declares `static inline` functions
  (`unknown type name 'inline'`). cJSON's own switch `ENABLE_CUSTOM_COMPILER_FLAGS=OFF` fixes that, and the
  Linux build uses the same switch so the comparison is fair. `CMAKE_POLICY_VERSION_MINIMUM=3.5` lets
  CMake 4 configure cJSON's old minimum version.
- **List what the target must have.** `needs` is checked on the target before anything is sent, so a
  missing tool is a clear error, not a half-finished build.

## 4. Run on QNX, then on Linux

```sh
qnx-parity run recipes/cjson.toml --target ssh:qnx-target --ssh-config ssh_config --out out
qnx-parity run recipes/cjson.toml --target local --out out
```

The first command fetches cJSON once on the host (cached per commit), streams it into
`$HOME/qnx-parity/cjson/` on the target, runs the build steps and the test command there under `nice`,
and copies the result files back. The second does the same in a temporary folder on the host. You now have:

```text
out/cjson/qnx/    results/build/ctest.xml  fingerprint.txt  run.json  log.txt
out/cjson/linux/  results/build/ctest.xml  fingerprint.txt  run.json  log.txt
```

A failing test is a result, not an error, so both commands finish normally even though one cJSON test fails
on QNX. Before anything is written, test durations are removed from every file and the machine's host name
is replaced with `qnx-target` or `linux-host`, so the folders are safe to commit.

## 5. Compare and read the verdict

```sh
qnx-parity compare out/cjson
```

With no exceptions file yet, the verdict is exit code `1` and the report shows why:

| Class | Tests |
|---|---:|
| qnx-only-fail | 1 |
| both-pass | 21 |

| Test | Linux | QNX | Reason |
|---|---|---|---|
| `misc_tests` | pass | fail | **none** |

Every test lands in one of six classes: `both-pass`, `both-fail` (an upstream baseline: it fails on Linux
too, so it is not a QNX problem), `qnx-only-fail`, `qnx-only-pass`, `missing-on-qnx` and
`missing-on-linux`. Only `qnx-only-fail` and `missing-on-qnx` need a written reason.

## 6. Draft the exception and investigate

```sh
qnx-parity explain out/cjson --draft
```

This appends an empty entry to `out/cjson/exceptions.toml` with the outcome on each side and the first
failure line (`SEGFAULT`) as a comment. An empty entry explains nothing, so the comparison keeps failing.
The whole loop, recorded from the committed results by
[`scripts/demo-explain.sh`](../scripts/demo-explain.sh):

<p align="center"><img src="media/explain-loop.svg" width="760" alt="Terminal: check fails with exit 1, explain --draft writes an empty entry, the reason is written, and check passes with exit 0"></p>

Now do the part only a person can do: find out why. The JUnit report holds only `SEGFAULT` for
`misc_tests`, so run that program by hand on the target to find the Unity test that crashes:
`cjson_should_not_follow_too_deep_circular_references`. It duplicates a circular list
and recurses up to `CJSON_CIRCULAR_LIMIT` (10000) levels before stopping. Two checks settle the cause:

- On Linux, the same test binary also crashes when the stack is limited with `ulimit -s 512`.
- On QNX, all 30 `misc_tests` pass when cJSON is built with `-DCJSON_CIRCULAR_LIMIT=1000`.

So the test needs a deeper main-thread stack than a QNX 8.0 process starts with. That is a platform
difference, not a cJSON bug and not a port gap. Write it down:

```toml
[[exception]]
match = "misc_tests"
class = "platform-difference"
reason = """\
Unity test cjson_should_not_follow_too_deep_circular_references calls cJSON_Duplicate on a circular \
list; cJSON recurses up to CJSON_CIRCULAR_LIMIT (10000) levels before giving up. ..."""
```

Pick the class honestly:

| Class | Use it when |
|---|---|
| `upstream-baseline` | the upstream project already knows the test is broken or flaky |
| `platform-difference` | QNX behaves differently by design, and the test assumes Linux behaviour |
| `port-gap` | the port is missing something that should be fixed; add a `link` to the issue |
| `environment` | the target setup (no network, a missing tool) causes it, not QNX or the code |

The reason must be at least 20 characters. Aim for three sentences: what fails, why, and what you checked.

## 7. Keep it honest in CI

Commit the results and the exceptions file, then gate every pull request on them. CI never needs a QNX
target ([docs/ci.md](ci.md)):

```sh
qnx-parity check examples/*/ --strict --format junit --output parity-junit.xml
```

<p align="center"><img src="media/check-examples.svg" width="600" alt="Terminal: check over three committed example folders, each with no unexplained difference, exit 0"></p>

`check` fails with `1` when a QNX-only failure has no reason, and with `2` under `--strict` when an
exception has gone stale because the test passes again. Delete a stale entry instead of keeping it "just in
case": a reason that no longer matches anything is a reason nobody has checked.

## 8. Next steps

- Try a second suite. [`recipes/googletest.toml`](../recipes/googletest.toml) shows per-`TEST()` results
  from GoogleTest XML; [`recipes/more-itertools.toml`](../recipes/more-itertools.toml) shows a pure-Python
  suite run from a virtual environment inside the working folder.
- Read the decision records in [`decisions/`](decisions/) for the rules behind the classes, exit codes and
  SSH transport.
- The results table for all committed examples is in [`examples/README.md`](../examples/README.md).
