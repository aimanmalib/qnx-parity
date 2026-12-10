"""The local Linux host: the reference side of a comparison."""

from __future__ import annotations

import os
import shutil
import tempfile
from typing import IO

from qnxparity.targets.base import Done, Target, spawn


class LocalTarget(Target):
    """Runs in a fresh temporary folder, with the host's own PATH and toolchain."""

    kind = "local"

    def __init__(self, workdir: str | None = None, keep: bool = False):
        self._temp = workdir is None
        self.workdir = workdir or tempfile.mkdtemp(prefix="qnx-parity-")
        self.keep = keep
        os.makedirs(self.workdir, exist_ok=True)

    def label(self) -> str:
        return "local"

    def shell(self, command: str, timeout: int, stdin: IO[bytes] | None = None) -> Done:
        return spawn(["sh", "-c", command], timeout, stdin=stdin, cwd=self.workdir)

    def close(self) -> None:
        if self._temp and not self.keep:
            shutil.rmtree(self.workdir, ignore_errors=True)
