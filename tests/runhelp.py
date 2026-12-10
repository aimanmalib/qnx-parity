"""Helpers for tests that run recipes on the local target and on the fake SSH target."""

import contextlib
import os
import pathlib
import shutil
import tempfile
import unittest
from unittest import mock

from qnxparity.config import defaults

FAKESSH = pathlib.Path(__file__).resolve().parent / "fakessh"
HAVE_TOOLS = all(shutil.which(t) for t in ("cc", "make", "tar"))


def needs_tools(cls):
    return unittest.skipUnless(HAVE_TOOLS, "needs cc, make and tar on the host")(cls)


class RunCase(unittest.TestCase):
    """Each test gets a temporary out/ folder, a fake remote home and the fake ssh first on PATH."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="qp-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = self.tmp / "remote-home"
        self.home.mkdir()
        self.out = self.tmp / "out"
        self.sshlog = self.tmp / "ssh.log"
        env = {"PATH": f"{FAKESSH}{os.pathsep}{os.environ.get('PATH', '')}",
               "FAKESSH_HOME": str(self.home), "FAKESSH_LOG": str(self.sshlog), "FAKESSH_ENV": "FAKE_QNX=1"}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

    @contextlib.contextmanager
    def fingerprint_commands(self, commands):
        with mock.patch.dict(defaults()["fingerprint"], {"commands": commands}):
            yield

    def write(self, rel: str, text: str) -> pathlib.Path:
        path = self.tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path
