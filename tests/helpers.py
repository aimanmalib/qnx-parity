"""Shared test helpers."""

import pathlib

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"


def fixture(name: str) -> pathlib.Path:
    return FIXTURES / name


def outcome_map(results) -> dict:
    return {r.id: r.outcome for r in results}
