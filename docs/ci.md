# Parity gate in CI

QNX 8.0 targets do not run in hosted CI, and the tool never needs one there. The QNX results are
produced on your own target, committed as files, and checked on every pull request. A change that
adds a test failing only on QNX, or a test missing on QNX, without a written reason turns the build red.

## 1. Keep the results in the port's repository

Run the recipe on both targets, then move the run folders next to the exceptions file:

```sh
qnx-parity run recipes/mylib.toml --target ssh:qnx-target --ssh-config ssh_config   # out/mylib/qnx/
qnx-parity run recipes/mylib.toml --target local                                    # out/mylib/linux/
mkdir -p parity && cp -r out/mylib parity/mylib
qnx-parity explain parity/mylib --draft     # one empty entry per unexplained difference
$EDITOR parity/mylib/exceptions.toml        # class + reason for each entry
qnx-parity check parity/mylib --strict      # exit 0 before you commit
```

Each folder is one recipe:

```text
parity/mylib/
  exceptions.toml        # the written reason for every QNX-only difference
  qnx/   fingerprint.txt run.json results/…
  linux/ fingerprint.txt run.json results/…
```

`run` writes the results without durations or machine names, so the files are safe to commit. Commit
the whole folder, including `fingerprint.txt`: `check` refuses a run without one, because results that
cannot be traced to a target are not evidence. The build log (`log.txt`) is optional.

## 2. Check them on every pull request

GitHub Actions; any CI with Python 3.11 or newer works the same way, and the tool has no dependencies:

```yaml
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - run: pip install git+https://github.com/aimanmalib/qnx-parity
      - name: Parity gate
        run: qnx-parity check parity/*/ --strict --format junit --output parity-junit.xml
      - if: always()
        uses: actions/upload-artifact@v4
        with:
          name: parity-junit
          path: parity-junit.xml
```

`check` takes any number of folders and writes one JUnit file: one test suite per folder, one test
case per upstream test. Test-report viewers show an unexplained difference as a failed test carrying
the QNX failure message; an explained one passes, with its class and reason as output.

This repository runs the same gate on its own [`examples/`](../examples/README.md) in
[`.github/workflows/ci.yml`](../.github/workflows/ci.yml).

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | every difference has a reason |
| 1 | a test fails or is missing only on QNX and nothing explains it (or its entry has no reason yet) |
| 2 | with `--strict`: an exception explains nothing any more (the test was fixed or renamed) |
| 3 | a folder cannot be read: no results, an invalid exceptions file, or no fingerprint |
| 64 | wrong command line |

With several folders, the exit code is the most serious one any folder returned (3, then 1, then 2).
The values and their order live in `qnxparity/defaults.toml` (`[exit]`, `[check]`).

## When the gate fails

- **New QNX-only failure.** Read the QNX log of the run, decide whether it is a port gap, a platform
  difference, an environment issue or an upstream baseline, and write the reason. A reason shorter than
  one sentence does not count.
- **Stale exception.** The test now passes or no longer exists. Delete the entry; `--strict` keeps the
  file honest.
- **No fingerprint.** The run folder was copied by hand or cut short. Run the recipe again.
