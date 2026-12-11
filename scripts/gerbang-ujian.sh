#!/usr/bin/env bash
# Local quality gate: run before every commit. Host only; needs no network and no QNX target.
set -euo pipefail
cd "$(dirname "$0")/.."

for f in scripts/*.sh; do bash -n "$f"; done
python3 -m compileall -q qnxparity
# CI runs Python 3.11, which rejects syntax that newer hosts accept (PEP 701 f-strings).
# When a 3.11 interpreter is on PATH, byte-compile every Python folder with it too.
if command -v python3.11 >/dev/null 2>&1; then
  python3.11 -m compileall -q qnxparity scripts tests video
fi
python3 -m unittest discover -s tests -t . -v 2>&1 | tail -n 5
# Committed example results must keep passing the strict comparison (no QNX needed: results are files).
# Same call as the CI parity gate; with no example folders there is nothing to check.
set -- examples/*/qnx
if [ -e "$1" ]; then
  python3 -m qnxparity check "${@%/qnx}" --strict >/dev/null
fi
