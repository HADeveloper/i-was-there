#!/bin/bash
# One heavy GPU job at a time on this 16 GB Mac, first come first served. Usage: tools/gpu.sh <command...>
L="${TMPDIR:-/tmp}/iwt-gpu.lock"; Q="$L.q"; mkdir -p "$Q"
T="$Q/${GPU_FIRST:+0}$(perl -MTime::HiRes=time -e 'printf "%.6f",time')-$$"; echo $$ > "$T"
trap 'rm -f "$T"; [ "$(cat "$L/pid" 2>/dev/null)" = "$$" ] && rm -rf "$L"' EXIT; trap 'exit 130' INT TERM
alive() { local p; p=$(cat "$1" 2>/dev/null); [ -n "$p" ] && kill -0 "$p" 2>/dev/null; }
while :; do
  for t in "$Q"/*; do alive "$t" && break; rm -f "$t"; done            # t = oldest live ticket
  if [ "$t" = "$T" ]; then
    [ -d "$L" ] && ! alive "$L/pid" && sleep 1 && ! alive "$L/pid" && rm -rf "$L"
    mkdir "$L" 2>/dev/null && { echo $$ > "$L/pid"; break; }
  fi
  sleep 2
done
rm -f "$T"; "$@"
