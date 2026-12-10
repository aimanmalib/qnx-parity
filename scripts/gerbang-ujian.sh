#!/usr/bin/env bash
# Local quality gate: run before every commit. Host only; needs no network and no QNX target.
set -euo pipefail
cd "$(dirname "$0")/.."

for f in scripts/*.sh; do bash -n "$f"; done
python3 -m compileall -q qnxparity
python3 -m unittest discover -s tests -t . -v 2>&1 | tail -n 5
# Committed example results must keep passing the strict comparison (no QNX needed: results are files).
for d in examples/*/; do
  [ -d "$d/qnx" ] && [ -d "$d/linux" ] || continue
  python3 -m qnxparity check "$d" --strict >/dev/null
done
