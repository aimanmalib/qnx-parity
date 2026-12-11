#!/usr/bin/env bash
# Replays the explain loop on a copy of examples/cjson whose written reason has been removed.
# Real commands on real committed QNX 8.0 and Linux results; no target and no network needed.
# Used by the README and docs/tutorial.md images:  python3 scripts/term_svg.py OUT.svg -- bash scripts/demo-explain.sh
set -u
repo=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -R "$repo/examples/cjson" "$work/cjson"
rm -f "$work/cjson/exceptions.toml" "$work/cjson/REPORT.md"
cd "$work" || exit 3

q() {
  printf '$ qnx-parity %s\n' "$*"
  PYTHONPATH="$repo" python3 -m qnxparity "$@" 2>&1
  printf '[exit %s]\n\n' "$?"
}

q check cjson
q explain cjson --draft
printf '$ grep -A2 "^match" cjson/exceptions.toml\n'
grep -A2 '^match' cjson/exceptions.toml
printf '\n# a person investigates and writes the class and reason (see examples/cjson/exceptions.toml)\n\n'
cp "$repo/examples/cjson/exceptions.toml" cjson/exceptions.toml
q check cjson --strict
