"""Targets a recipe can run on: ``local`` (Linux reference) or ``ssh:<alias>`` (QNX 8.0)."""

from __future__ import annotations

from qnxparity.targets.base import Target, TargetError
from qnxparity.targets.local import LocalTarget
from qnxparity.targets.ssh import SshTarget


def make_target(spec: str, ssh_config: str | None = None, workdir: str | None = None,
                keep: bool = False) -> Target:
    """Build a target from its command-line spelling."""
    if spec == "local":
        return LocalTarget(workdir, keep=keep)
    if spec.startswith("ssh:"):
        return SshTarget(spec[4:], config=ssh_config, workdir=workdir)
    raise TargetError(f"unknown target {spec!r}: use 'local' or 'ssh:<host alias>'")
