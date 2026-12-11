# 0011: two Python packages from qnx-ports as recipes (filelock, h11)

Status: accepted · 2026-12-12

## Context

The QNX open-source ports project keeps its package recipes in `qnx-ports/aports`. Its `extra/` tree has
dozens of `python3-*` packages, each an `APKBUILD` that pins a version (`pkgver`) and runs the package's
own pytest suite in `check()`. These are the people a parity tool is for: every package they port has an
upstream suite and a Linux behaviour to compare with. Two of them run as `examples/` folders here.

## Decision

1. **Packages: `python3-filelock` 3.18.0 and `python3-h11` 0.16.0.** Both are pure Python with permissive
   licences (Unlicense, MIT) and a pytest suite that their `APKBUILD` runs. filelock was chosen because it
   uses the operating system directly (`fcntl` locks, file modes, the umask, threads), so a difference
   between QNX and Linux would show up there first. h11 is a protocol library with no OS calls, a control
   that should pass the same way everywhere. The packages the OpenPLC port already depends on (pyserial,
   pymodbus, psutil, python-dotenv) and more-itertools (already an example) were left out.
2. **Same version and test selection as the `APKBUILD`.** Each recipe names its `APKBUILD` URL, pins the
   upstream git commit of the tag that matches `pkgver`, and runs the same test paths. filelock leaves out
   the asyncio tests, as its `APKBUILD` does, and also the virtualenv test, which needs another packaging
   tool and does not test locking.
3. **Source in a virtual environment, not the installed package.** Neither package is installed on the
   lab target, and installing system packages there is not ours to do. The recipe runs the pinned source
   from a virtual environment on both sides, so QNX and Linux run the same code. filelock's version module
   is generated at release time, so the recipe writes it with the pinned version.
4. **Python on Linux.** The target has Python 3.14. The Linux reference uses Python 3.14 as well
   (`PYTHON=<path to python3.14>`; the recipes default to `python3`), so a difference cannot come from the
   interpreter version.

## Result

Both suites have the same outcome on QNX 8.0 and Linux: filelock 111 tests (91 pass and 20 Windows-only
tests are skipped on both), h11 78 tests, all passing. No exception is needed, and `check --strict` is
clean for both folders. A port with no differences is a useful result too: it is evidence the package
behaves on QNX as it does on Linux, kept next to the commit that showed it.

## Consequences

- Six example folders, five of them built and run on the target by `run`.
- Updating a package means changing `rev` (and the comment naming `pkgver`) in its recipe, then running it
  again on both sides.
