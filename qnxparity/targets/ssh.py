"""A QNX 8.0 target reached over SSH.

What the QNX Software Development Platform quick-start target (QSTI) expects, learned on a real one:

* A non-interactive SSH session starts with a minimal PATH (``/proc/boot:/system/bin``), which lacks
  ``/usr/bin`` where tar, make and the native clang live. Every command sets the PATH itself.
* There is no file-sync tool: sources go in and results come back as ``tar`` streams over the SSH channel.
* There is no ``date`` or ``/proc/sys/kernel/random/boot_id``: the boot identity comes from
  ``pidin info`` (BootTime), see ``[fingerprint]`` in defaults.toml.
* The tool runs as an ordinary user, never asks for elevated rights and writes only under its own
  working folder (``$HOME/qnx-parity`` by default). Builds and tests run under ``nice``.
"""

from __future__ import annotations

import shlex
from typing import IO

from qnxparity.config import defaults
from qnxparity.targets.base import Done, Target, TargetError, spawn


class SshTarget(Target):
    kind = "ssh"

    def __init__(self, alias: str, config: str | None = None, workdir: str | None = None,
                 path: list[str] | None = None):
        cfg = defaults()
        if not alias or alias.startswith("-"):
            raise TargetError(f"invalid SSH host alias {alias!r}")
        self.alias = alias
        self.config = config
        self.workdir = workdir or cfg["target"]["workdir"]
        self.path = path or cfg["target"]["path"]

    def label(self) -> str:
        return f"ssh:{self.alias}"

    def argv(self, remote: str) -> list[str]:
        """The ssh command line that runs ``remote`` (one shell string) on the target."""
        cfg = defaults()["ssh"]
        argv = [cfg["program"], *cfg["options"]]
        if self.config:
            argv += ["-F", self.config]
        return argv + [self.alias, remote]

    def wrap(self, command: str) -> str:
        """``command`` prefixed with the PATH the target needs, run by sh whatever the login shell is."""
        path = ":".join(self.path)
        return f"PATH={shlex.quote(path)}; export PATH; exec sh -c {shlex.quote(command)}"

    def shell(self, command: str, timeout: int, stdin: IO[bytes] | None = None) -> Done:
        try:
            done = spawn(self.argv(self.wrap(command)), timeout, stdin=stdin)
        except FileNotFoundError:
            raise TargetError(f"{defaults()['ssh']['program']!r} not found on the host") from None
        if done.rc == 255:
            raise TargetError(f"cannot reach {self.alias} over SSH: {done.text.strip()[-300:]}")
        return done
