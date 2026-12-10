import io
import pathlib
import subprocess
import tarfile
import tempfile
import unittest

from qnxparity.recipe import parse
from qnxparity.source import fetch, pack, unpack
from qnxparity.targets.base import SourceError, quote_path
from qnxparity.targets.ssh import SshTarget


class QuoteTest(unittest.TestCase):
    def test_home_expands_on_the_target_and_the_rest_is_quoted(self):
        self.assertEqual(quote_path("$HOME/qnx-parity/a b"), "\"$HOME\"/'qnx-parity/a b'")
        self.assertEqual(quote_path("~/x"), '"$HOME"/x')
        self.assertEqual(quote_path("/data/x;rm"), "'/data/x;rm'")

    def test_ssh_command_line(self):
        t = SshTarget("qnx-target", config="cfg", workdir="$HOME/w")
        argv = t.argv(t.wrap("make"))
        self.assertEqual(argv[:5], ["ssh", "-o", "BatchMode=yes", "-F", "cfg"])
        self.assertEqual(argv[5], "qnx-target")
        self.assertTrue(argv[6].startswith("PATH=/usr/bin:/bin:/proc/boot:/system/bin; export PATH; exec sh -c "))


class TarTest(unittest.TestCase):
    def test_pack_skips_git_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / ".git").mkdir()
            (root / ".git" / "HEAD").write_text("x")
            (root / "a.c").write_text("int x;")
            with pack(root) as f, tarfile.open(fileobj=f) as tar:
                self.assertEqual(tar.getnames(), ["a.c"])

    def test_unpack_refuses_paths_outside_the_folder(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            info = tarfile.TarInfo("../escape.xml")
            info.size = 1
            tar.addfile(info, io.BytesIO(b"x"))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SourceError):
                unpack(buf.getvalue(), pathlib.Path(tmp) / "results")
            self.assertFalse((pathlib.Path(tmp) / "escape.xml").exists())


def _git(*args, cwd):
    import os
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.org",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.org")
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


class GitSourceTest(unittest.TestCase):
    def test_fetches_the_pinned_commit_not_the_branch_tip(self):
        with tempfile.TemporaryDirectory() as tmp:
            up = pathlib.Path(tmp) / "upstream"
            up.mkdir()
            _git("init", "-q", cwd=up)
            (up / "v.txt").write_text("one\n")
            _git("add", "v.txt", cwd=up)
            _git("commit", "-qm", "one", cwd=up)
            pinned = _git("rev-parse", "HEAD", cwd=up).strip()
            (up / "v.txt").write_text("two\n")
            _git("commit", "-qam", "two", cwd=up)
            text = (f'[source]\ngit = "{up}"\nrev = "{pinned}"\n[build]\nsteps = []\n'
                    '[test]\ncommand = "true"\nresults = ["*.tap"]\n')
            r = parse(text, pathlib.Path(tmp) / "up.toml")
            tree = fetch(r, pathlib.Path(tmp) / "cache", 60)
            self.assertEqual((tree / "v.txt").read_text(), "one\n")
            self.assertEqual(fetch(r, pathlib.Path(tmp) / "cache", 60), tree)  # cached
            bad = parse(text.replace(pinned, "f" * 40), pathlib.Path(tmp) / "bad.toml")
            with self.assertRaises(SourceError):
                fetch(bad, pathlib.Path(tmp) / "cache", 60)


if __name__ == "__main__":
    unittest.main()
