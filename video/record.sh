#!/usr/bin/env bash
# Records the demo video's terminal take on a real QNX 8.0 target and a Linux host.
#
#   video/record.sh SSH_CONFIG [OUT_DIR]
#
# SSH_CONFIG must define the host alias `qnx-target` (see docs/tutorial.md, step 2); it is copied into
# a throwaway clone of HEAD as ./ssh_config and never committed. The take is OUT_DIR/term.cast
# (default video/work) plus OUT_DIR/marks.txt, the take time of every "@mark" in video/steps.txt.
# Needs asciinema. Durations never reach the screen: qnx-parity removes them from what it prints.
set -eu
cfg=${1:?usage: video/record.sh SSH_CONFIG [OUT_DIR]}
repo=$(cd "$(dirname "$0")/.." && pwd)
out=$(mkdir -p "${2:-$repo/video/work}" && cd "${2:-$repo/video/work}" && pwd)
cols=${VIDEO_COLS:-108}
rows=${VIDEO_ROWS:-30}
command -v asciinema >/dev/null || { echo "record.sh: asciinema is not on PATH" >&2; exit 2; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$repo" archive HEAD | tar -x -C "$work/"
mkdir -p "$work/video"
cp "$repo/video/steps.txt" "$repo/video/play.sh" "$work/video/"
install -m 600 "$cfg" "$work/ssh_config"
mkdir -p "$work/.bin"
printf '#!/bin/sh\nPYTHONPATH=%q exec python3 -m qnxparity "$@"\n' "$work" > "$work/.bin/qnx-parity"
chmod +x "$work/.bin/qnx-parity"
rm -f "$out/marks.txt"

cd "$work"
PATH="$work/.bin:$PATH" MARKS="$out/marks.txt" PS1='$ ' asciinema rec --overwrite -q --cols "$cols" --rows "$rows" \
  -c "bash video/play.sh video/steps.txt" "$out/term.cast"
echo "record.sh: $out/term.cast"
