"""Load the packaged defaults (``defaults.toml``)."""

from __future__ import annotations

import tomllib
from functools import lru_cache
from importlib import resources
from typing import Any

REQUIRED_EXIT_CODES = ("ok", "unexplained", "stale", "error", "usage")


class ConfigError(ValueError):
    """The defaults file is missing a value or holds an invalid one."""


def parse(text: str) -> dict[str, Any]:
    """Parse and validate defaults given as TOML text."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"defaults.toml: {exc}") from exc
    codes = data.get("exit")
    if not isinstance(codes, dict):
        raise ConfigError("defaults.toml: missing [exit] table")
    for name in REQUIRED_EXIT_CODES:
        value = codes.get(name)
        if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 125:
            raise ConfigError(f"defaults.toml: [exit] {name} must be an integer 0-125")
    if len(set(codes[n] for n in REQUIRED_EXIT_CODES)) != len(REQUIRED_EXIT_CODES):
        raise ConfigError("defaults.toml: [exit] codes must be distinct")
    return data


@lru_cache(maxsize=1)
def defaults() -> dict[str, Any]:
    """Return the packaged defaults, parsed once."""
    text = resources.files("qnxparity").joinpath("defaults.toml").read_text(encoding="utf-8")
    return parse(text)


def exit_code(name: str) -> int:
    """Return the configured exit code called ``name``."""
    return int(defaults()["exit"][name])
