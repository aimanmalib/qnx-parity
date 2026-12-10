"""Host side of a run: fetch the recipe's source at its pinned commit and pack it for the target.

Sources are fetched on the host, never on the target, so the target needs no network access and
both sides build exactly the same tree.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
from typing import IO

from qnxparity.config import defaults
from qnxparity.recipe import Recipe
from qnxparity.targets.base import SourceError

READY = ".qnx-parity-ready"


def _git_env() -> dict[str, str]:
    """The host environment without GIT_* variables that would point git at another repository."""
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {"GIT_TERMINAL_PROMPT": "0"}


def _git(args: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", *args], cwd=cwd, env=_git_env(), capture_output=True,
                              text=True, timeout=timeout)
    except FileNotFoundError:
        raise SourceError("git is needed on the host to fetch the recipe's source") from None
    except subprocess.TimeoutExpired:
        raise SourceError(f"git {args[0]} did not finish in {timeout} s") from None


def fetch(recipe: Recipe, cache_root: Path, timeout: int) -> Path:
    """Folder holding the recipe's source tree; git sources are cached per commit."""
    if recipe.source_path is not None:
        return recipe.source_path
    dest = cache_root / f"{recipe.name}@{recipe.rev[:12]}"
    if (dest / READY).is_file():
        return dest
    cache_root.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f".{recipe.name}-", dir=cache_root))
    try:
        for args in (["init", "-q"], ["remote", "add", "origin", recipe.git]):
            _git(args, work, timeout)
        got = _git(["fetch", "-q", "--depth", "1", "origin", recipe.rev], work, timeout)
        if got.returncode != 0:  # servers that refuse a fetch by commit id: fetch everything
            got = _git(["fetch", "-q", "origin"], work, timeout)
        if got.returncode != 0:
            raise SourceError(f"cannot fetch {recipe.git}: {got.stderr.strip()[-300:]}")
        done = _git(["-c", "advice.detachedHead=false", "checkout", "-q", recipe.rev], work, timeout)
        if done.returncode != 0:
            raise SourceError(f"commit {recipe.rev} not found in {recipe.git}")
        head = _git(["rev-parse", "HEAD"], work, timeout).stdout.strip()
        if head != recipe.rev:
            raise SourceError(f"checked out {head}, expected {recipe.rev}")
        (work / READY).write_text(recipe.rev + "\n", encoding="utf-8")
        shutil.rmtree(dest, ignore_errors=True)
        work.rename(dest)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return dest


def pack(folder: Path) -> IO[bytes]:
    """An uncompressed tar of ``folder`` (top level = folder contents), rewound and ready to read."""
    skip = set(defaults()["source"]["exclude"]) | {READY}
    out = tempfile.TemporaryFile()

    def keep(info: tarfile.TarInfo) -> tarfile.TarInfo | None:
        if set(Path(info.name).parts) & skip:
            return None
        info.uid = info.gid = 0
        info.uname = info.gname = ""
        return info

    with tarfile.open(fileobj=out, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for entry in sorted(folder.iterdir()):
            tar.add(entry, arcname=entry.name, filter=keep)
    out.seek(0)
    return out


def unpack(data: bytes, dest: Path) -> None:
    """Extract a tar stream of result files into ``dest``, refusing links and paths outside it."""
    import io

    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as tar:
        for member in tar.getmembers():
            target = (dest / member.name).resolve()
            if not member.isreg() and not member.isdir():
                continue
            if root not in target.parents and target != root:
                raise SourceError(f"result archive holds a path outside the run folder: {member.name}")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            src = tar.extractfile(member)
            target.write_bytes(src.read() if src else b"")
