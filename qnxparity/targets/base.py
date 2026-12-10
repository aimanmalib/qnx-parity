"""What every target offers: run a POSIX shell command, move files in and out with ``tar``.

A target is a place where a recipe is built and tested: the local Linux host (the reference) or a
QNX 8.0 system reached over SSH. Both are driven through the same small surface, so the runner and
its tests do not care which one they talk to.
"""

from __future__ import annotations

import os
import shlex
import signal
import subprocess
from dataclasses import dataclass
from typing import IO

FP_MARK = "--qnx-parity-fingerprint--"


class RunFailed(Exception):
    """A run could not produce trustworthy results. Subclasses name the reason."""


class TargetError(RunFailed):
    """The target cannot be reached, or lacks a command the recipe needs."""


class SourceError(RunFailed):
    """The recipe's source could not be fetched or packed on the host."""


class BuildFailed(RunFailed):
    """A build step exited with a non-zero status."""


class StepTimeout(RunFailed):
    """A build or test step ran longer than its limit and was stopped."""


class RunInvalid(RunFailed):
    """The target's fingerprint changed during the run (rebooted or replaced): results are discarded."""


class NoResults(RunFailed):
    """The test command finished but no file matched the recipe's result globs."""


@dataclass(frozen=True)
class Done:
    rc: int
    output: bytes

    @property
    def text(self) -> str:
        return self.output.decode("utf-8", errors="replace")


def quote_path(path: str) -> str:
    """Quote a path for sh, leaving a leading ``$HOME`` or ``~`` to expand on the target."""
    for prefix in ("$HOME/", "~/"):
        if path.startswith(prefix):
            return '"$HOME"/' + shlex.quote(path[len(prefix):])
    if path in ("$HOME", "~"):
        return '"$HOME"'
    return shlex.quote(path)


def spawn(argv: list[str], timeout: int, stdin: IO[bytes] | None = None, cwd: str | None = None,
          env: dict[str, str] | None = None) -> Done:
    """Run ``argv`` in its own process group; on timeout, stop the whole group and raise."""
    proc = subprocess.Popen(argv, stdin=stdin if stdin is not None else subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=cwd, env=env,
                            start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.communicate()
        raise StepTimeout(f"stopped after the {timeout} s step limit") from None
    return Done(proc.returncode, out)


class Target:
    """Base class. Subclasses set ``kind``, ``workdir`` and implement :meth:`shell`."""

    kind = ""
    workdir = ""

    def shell(self, command: str, timeout: int, stdin: IO[bytes] | None = None) -> Done:
        """Run ``command`` with sh on the target, with the target's PATH, and wait for it."""
        raise NotImplementedError

    def close(self) -> None:
        """Release anything the target holds (local temporary folders)."""

    def folder(self, name: str) -> str:
        """Quoted path of ``name`` under the working folder."""
        return quote_path(f"{self.workdir.rstrip('/')}/{name}")

    def fingerprint(self, commands: list[str], placeholder: str, timeout: int) -> str:
        """Output of the fingerprint commands, with the target's host name replaced by ``placeholder``."""
        script = f"uname -n; echo {FP_MARK}; " + "; ".join(f"{{ {c}; }}" for c in commands)
        done = self.shell(script, timeout)
        head, sep, body = done.text.partition(FP_MARK + "\n")
        if done.rc != 0 or not sep:
            raise TargetError(f"{self.kind} target did not answer the fingerprint commands: {done.text.strip()[:200]}")
        host = head.strip()
        lines = [ln.rstrip() for ln in body.splitlines() if ln.strip()]
        if host:
            lines = [ln.replace(host, placeholder) for ln in lines]
        return "\n".join(lines)

    def missing(self, needs: tuple[str, ...], timeout: int) -> list[str]:
        """Commands from ``needs`` that the target does not have."""
        if not needs:
            return []
        script = "for c in " + " ".join(shlex.quote(n) for n in needs) + \
            '; do command -v "$c" >/dev/null 2>&1 || echo "$c"; done'
        done = self.shell(script, timeout)
        return done.text.split()

    def send(self, tarball: IO[bytes], name: str, timeout: int) -> None:
        """Replace folder ``name`` under the working folder with the contents of ``tarball``."""
        d = self.folder(name)
        done = self.shell(f"rm -rf {d} && mkdir -p {d} && cd {d} && tar -xf -", timeout, stdin=tarball)
        if done.rc != 0:
            raise TargetError(f"could not unpack the source on the target: {done.text.strip()[:300]}")

    def matches(self, name: str, globs: tuple[str, ...], timeout: int) -> list[str]:
        """Files under folder ``name`` that match the recipe's result globs (expanded by the target's sh)."""
        script = f"cd {self.folder(name)} && for f in {' '.join(globs)}; do [ -f \"$f\" ] && echo \"$f\"; done; true"
        done = self.shell(script, timeout)
        return sorted(set(ln for ln in done.text.splitlines() if ln.strip()))

    def fetch(self, name: str, files: list[str], timeout: int) -> bytes:
        """A tar stream holding ``files`` (relative to folder ``name``)."""
        quoted = " ".join(shlex.quote(f) for f in files)
        done = self.shell(f"cd {self.folder(name)} && tar -cf - -- {quoted}", timeout)
        if done.rc != 0:
            raise TargetError(f"could not pack the result files on the target (exit {done.rc})")
        return done.output
