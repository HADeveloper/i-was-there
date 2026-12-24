#!/bin/bash
# One heavy GPU job at a time on this 16 GB Mac. Usage: tools/gpu.sh <command...>
# Jobs wait their turn; the lock frees itself if the holder dies.
L="${TMPDIR:-/tmp}/iwt-gpu.lock"
while ! mkdir "$L" 2>/dev/null; do
  p=$(cat "$L/pid" 2>/dev/null)
  if [ -n "$p" ] && ! kill -0 "$p" 2>/dev/null; then rm -rf "$L"; continue; fi
  sleep 2
done
echo $$ > "$L/pid"
trap 'rm -rf "$L"' EXIT INT TERM
"$@"
