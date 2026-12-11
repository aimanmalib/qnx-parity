#!/usr/bin/env bash
# Plays video/steps.txt in the current folder for the terminal take: each command is typed after a
# prompt, really runs, and its exit status is printed. "@mark NAME" writes the take time of that point
# to $MARKS so the video can cut on it without guessing.
set -u
steps=${1:?usage: play.sh STEPS}
type_s=${VIDEO_TYPE_S:-0.025}
marks=${MARKS:-/dev/null}
t0=$(date +%s.%N)

prompt() { printf '\033[38;2;232;162;58m~/qnx-parity\033[0m $ '; }
type_out() {
  local s=$1 i
  for ((i = 0; i < ${#s}; i++)); do printf '%s' "${s:i:1}"; sleep "$type_s"; done
  printf '\n'
}

while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in
    ''|'#'*) continue ;;
    '@pause '*) sleep "${line#@pause }" ;;
    '@mark '*) printf '%s %s\n' "${line#@mark }" "$(echo "$(date +%s.%N) - $t0" | bc)" >> "$marks" ;;
    '@note '*) printf '\033[38;2;127;149;141m# %s\033[0m\n' "${line#@note }"; sleep 1.5 ;;
    *)
      prompt; sleep 0.4; type_out "$line"
      bash -c "$line" 2>&1 </dev/null
      rc=$?
      if [ "$rc" = 0 ]; then c='127;182;164'; else c='224;112;92'; fi
      printf '\033[38;2;%sm[exit %s]\033[0m\n\n' "$c" "$rc"
      sleep 1.2 ;;
  esac
done < "$steps"
prompt; sleep 1
