#!/usr/bin/env bash
# Local quality gate: run before every commit. Host only; needs no network and no QNX target.
set -euo pipefail
cd "$(dirname "$0")/.."

for f in scripts/*.sh; do bash -n "$f"; done
python3 -m compileall -q qnxparity
python3 -m unittest discover -s tests -t . -v 2>&1 | tail -n 5
