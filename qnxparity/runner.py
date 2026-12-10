"""``qnx-parity run``: build a recipe and run its test suite on one target, then store the results.

The run folder it writes (``<out>/<recipe>/<linux|qnx>/``) is exactly what ``compare`` reads:
``results/`` (result files, durations removed), ``fingerprint.txt``, ``run.json`` and ``log.txt``.
A run that fails half-way leaves the previous run folder untouched and writes ``<name>.failed.log``.
"""

from __future__ import annotations

import argparse
import json
import shlex
import shutil
import sys
from pathlib import Path

from qnxparity import __version__, normalise, source
from qnxparity.config import defaults, exit_code
from qnxparity.recipe import Recipe, RecipeError, load
from qnxparity.targets import make_target
from qnxparity.targets.base import (BuildFailed, NoResults, RunFailed, RunInvalid, Target,
                                    TargetError)

SRC = "src"


class Log:
    """Collects what the run did and printed, durations removed before it is written."""

    def __init__(self, echo: bool = False):
        self.lines: list[str] = []
        self.echo = echo

    def add(self, text: str) -> None:
        text = normalise.scrub(text.rstrip("\n"))
        self.lines.append(text)
        if self.echo:
            print(text, file=sys.stderr)

    def text(self) -> str:
        return "\n".join(self.lines) + "\n"


def _step(target: Target, recipe: Recipe, command: str, timeout: int, nice: int) -> str:
    """The shell line for one build or test step: into the source folder, recipe env, lower priority."""
    exports = "".join(f"{k}={shlex.quote(v)}; export {k}; " for k, v in sorted(recipe.env.items()))
    runner = f"nice -n {nice} sh -c" if nice else "sh -c"
    return f"cd {target.folder(f'{recipe.name}/{SRC}')} && {exports}{runner} {shlex.quote(command)}"


def execute(recipe: Recipe, target: Target, stage: Path, log: Log, cache: Path) -> dict:
    """Run every step of ``recipe`` on ``target`` and fill ``stage`` with the run folder."""
    cfg = defaults()
    timeout = recipe.timeout_s or cfg["target"]["step_timeout_s"]
    nice = cfg["target"]["nice"]
    fp_cmds, placeholder = cfg["fingerprint"]["commands"], cfg["target"]["hostname"][target.kind]
    before = target.fingerprint(fp_cmds, placeholder, timeout)
    log.add(f"# target {target.kind}: {before.splitlines()[0] if before else '?'}")
    missing = target.missing(recipe.needs, timeout)
    if missing:
        raise TargetError(f"the target lacks commands the recipe needs: {', '.join(missing)}")
    tree = source.fetch(recipe, cache, timeout)
    with source.pack(tree) as tarball:
        target.send(tarball, f"{recipe.name}/{SRC}", timeout)
    for n, step in enumerate(recipe.steps, 1):
        log.add(f"# build step {n}: {step}")
        done = target.shell(_step(target, recipe, step, timeout, nice), timeout)
        log.add(done.text)
        if done.rc != 0:
            raise BuildFailed(f"build step {n} exited with status {done.rc}: {step}")
    log.add(f"# test: {recipe.test_command}")
    done = target.shell(_step(target, recipe, recipe.test_command, timeout, nice), timeout)
    log.add(done.text)
    log.add(f"# test command exit status {done.rc}")
    files = target.matches(f"{recipe.name}/{SRC}", recipe.results, timeout)
    if not files:
        raise NoResults(f"no result file matched {', '.join(recipe.results)}")
    data = target.fetch(f"{recipe.name}/{SRC}", files, timeout)
    after = target.fingerprint(fp_cmds, placeholder, timeout)
    if after != before:
        raise RunInvalid("the target's fingerprint changed during the run (rebooted or replaced?)")
    results = stage / cfg["run"]["results_dir"]
    source.unpack(data, results)
    for path in sorted(p for p in results.rglob("*") if p.is_file()):
        normalise.scrub_file(path, f"{recipe.name}/{SRC}")
    meta = {"recipe": recipe.name, "rev": recipe.rev or "local", "format": recipe.format,
            "target": target.kind, "test_exit": done.rc, "files": files, "tool": __version__}
    (stage / cfg["run"]["fingerprint"]).write_text(before + "\n", encoding="utf-8")
    (stage / cfg["run"]["meta"]).write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def run_recipe(recipe: Recipe, target: Target, folder: Path, log: Log, cache: Path) -> dict:
    """Run into a staging folder; replace ``folder`` only when the run succeeded.

    ``cache`` is the host folder where git sources are kept, one per pinned commit.
    """
    stage = folder.with_name(f".{folder.name}.partial")
    failed = folder.with_name(f"{folder.name}.failed.log")
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    try:
        meta = execute(recipe, target, stage, log, cache)
    except RunFailed as exc:
        log.add(f"# run failed: {type(exc).__name__}: {exc}")
        failed.write_text(log.text(), encoding="utf-8")
        shutil.rmtree(stage, ignore_errors=True)
        raise
    finally:
        target.close()
    (stage / defaults()["run"]["log"]).write_text(log.text(), encoding="utf-8")
    shutil.rmtree(folder, ignore_errors=True)
    stage.rename(folder)
    failed.unlink(missing_ok=True)
    return meta


def add_arguments(sub: argparse.ArgumentParser) -> None:
    sub.add_argument("recipe", help="recipe file (TOML)")
    sub.add_argument("--target", required=True, metavar="SPEC", help="'local' or 'ssh:<host alias>'")
    sub.add_argument("--ssh-config", metavar="FILE", help="SSH client config that defines the host alias")
    sub.add_argument("--workdir", metavar="DIR",
                     help=f"working folder on the target (ssh default: {defaults()['target']['workdir']})")
    sub.add_argument("--out", metavar="DIR", help=f"results folder (default: {defaults()['output']['dir']})")
    sub.add_argument("--name", metavar="NAME", help="run folder name (default: linux for local, qnx for ssh)")
    sub.add_argument("--keep", action="store_true", help="keep the local temporary working folder")
    sub.add_argument("--verbose", action="store_true", help="echo build and test output")


def main(args: argparse.Namespace) -> int:
    cfg = defaults()
    try:
        recipe = load(args.recipe)
        target = make_target(args.target, args.ssh_config, args.workdir, args.keep)
    except (RecipeError, TargetError) as exc:
        print(f"qnx-parity run: {exc}", file=sys.stderr)
        return exit_code("usage")
    name = args.name or cfg["run"]["linux" if target.kind == "local" else "qnx"]
    out = Path(args.out or cfg["output"]["dir"])
    folder = out / recipe.name / name
    try:
        meta = run_recipe(recipe, target, folder, Log(args.verbose), out / cfg["source"]["cache"])
    except RunFailed as exc:
        print(f"qnx-parity run: {type(exc).__name__}: {exc} (log: {folder.name}.failed.log)", file=sys.stderr)
        return exit_code("error")
    print(f"{recipe.name} on {target.kind}: {len(meta['files'])} result file(s) in {folder}"
          f" (test command exit status {meta['test_exit']})")
    return exit_code("ok")
