"""Recipes: one TOML file that says how to fetch, build and test one upstream project.

    name = "cjson"                      # optional, defaults to the file name
    [source]
    git = "https://github.com/..."      # fetched on the host, at a pinned commit
    rev = "<40-character commit sha>"
    # or: path = "src"                  # a local folder, relative to the recipe file
    [build]
    steps = ["cmake -S . -B build", "cmake --build build"]
    [test]
    command = "cd build && ctest --output-junit ctest.xml"
    results = ["build/ctest.xml"]       # globs, relative to the source folder
    format = "junit"                    # optional: junit | tap | trs (guessed from the name)
    [env]
    CFLAGS = "-O1"
    [target]
    needs = ["cmake", "make"]           # commands that must exist on the target
    timeout_s = 600                     # optional, per step
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from qnxparity.parse import PARSERS

SHA = re.compile(r"[0-9a-f]{40}")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
TABLES = {
    "source": {"git", "rev", "path"},
    "build": {"steps"},
    "test": {"command", "results", "format"},
    "env": None,
    "target": {"needs", "timeout_s"},
}


class RecipeError(ValueError):
    """The recipe file is missing a value or holds an invalid one."""

    def __init__(self, path: str, message: str):
        super().__init__(f"{path}: {message}")


@dataclass(frozen=True)
class Recipe:
    name: str
    path: Path                 # the recipe file
    git: str = ""
    rev: str = ""
    source_path: Path | None = None
    steps: tuple[str, ...] = ()
    test_command: str = ""
    results: tuple[str, ...] = ()
    format: str | None = None
    env: dict[str, str] = field(default_factory=dict)
    needs: tuple[str, ...] = ()
    timeout_s: int | None = None


def _strings(value, where: str, path: str, allow_empty: bool = False) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        raise RecipeError(path, f"{where} must be a list of non-empty strings")
    if not value and not allow_empty:
        raise RecipeError(path, f"{where} must not be empty")
    return tuple(value)


def _text(table: dict, key: str, where: str, path: str, required: bool = True) -> str:
    value = table.get(key, "")
    if not isinstance(value, str) or (required and not value.strip()):
        raise RecipeError(path, f"{where}.{key} must be a non-empty string")
    return value


def _source(src: dict, base: Path, p: str) -> dict:
    if ("git" in src) == ("path" in src):
        raise RecipeError(p, "[source] needs either git + rev, or path")
    if "path" in src:
        folder = (base / _text(src, "path", "[source]", p)).resolve()
        if not folder.is_dir():
            raise RecipeError(p, f"[source] path {src['path']!r} is not a folder")
        return {"source_path": folder}
    rev = _text(src, "rev", "[source]", p)
    if not SHA.fullmatch(rev):
        raise RecipeError(p, "[source] rev must be a full 40-character commit sha (a tag or branch can move)")
    return {"git": _text(src, "git", "[source]", p), "rev": rev}


def parse(text: str, path: str | Path) -> Recipe:
    """Parse and validate a recipe given as TOML text; ``path`` locates relative source folders."""
    formats = tuple(PARSERS)
    path = Path(path)
    p = str(path)
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise RecipeError(p, str(exc)) from None
    for key, value in data.items():
        if key == "name":
            continue
        if key not in TABLES or not isinstance(value, dict):
            raise RecipeError(p, f"unknown key or table {key!r} (known: name, {', '.join(TABLES)})")
        allowed = TABLES[key]
        extra = sorted(set(value) - allowed) if allowed is not None else []
        if extra:
            raise RecipeError(p, f"[{key}] unknown key {extra[0]!r} (known: {', '.join(sorted(allowed))})")
    name = data.get("name", path.stem)
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise RecipeError(p, "name must be letters, digits, '.', '_' or '-'")
    for table in ("source", "build", "test"):
        if table not in data:
            raise RecipeError(p, f"missing [{table}] table")
    fields = _source(data["source"], path.parent, p)
    test = data["test"]
    fmt = test.get("format")
    if fmt is not None and fmt not in formats:
        raise RecipeError(p, f"[test] format must be one of {', '.join(formats)}")
    env = data.get("env", {})
    for key, value in env.items():
        if not ENV_NAME.fullmatch(key) or not isinstance(value, str):
            raise RecipeError(p, f"[env] {key!r} must be a variable name with a string value")
    target = data.get("target", {})
    timeout = target.get("timeout_s")
    if timeout is not None and (not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0):
        raise RecipeError(p, "[target] timeout_s must be a positive integer")
    return Recipe(
        name=name,
        path=path,
        steps=_strings(data["build"].get("steps", []), "[build] steps", p, allow_empty=True),
        test_command=_text(test, "command", "[test]", p),
        results=_strings(test.get("results", []), "[test] results", p),
        format=fmt,
        env=dict(env),
        needs=_strings(target.get("needs", []), "[target] needs", p, allow_empty=True),
        timeout_s=timeout,
        **fields,
    )


def load(path: str | Path) -> Recipe:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RecipeError(str(path), exc.strerror or "cannot read the file") from None
    return parse(text, path)
