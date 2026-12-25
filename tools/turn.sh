#!/bin/bash
# Six browsers at a time on this machine, whoever asks. tools/turn.sh node tools/still.mjs ...
D=${TMPDIR:-/tmp}/iwt-turns; mkdir -p "$D"
while :; do for i in 1 2 3 4 5 6; do
  if mkdir "$D/$i" 2>/dev/null; then echo $$ > "$D/$i/pid"; trap 'rm -f "$D/$i/pid"; rmdir "$D/$i"' EXIT; "$@"; exit $?; fi
  p=$(cat "$D/$i/pid" 2>/dev/null); [ -n "$p" ] && ! kill -0 "$p" 2>/dev/null && { rm -f "$D/$i/pid"; rmdir "$D/$i" 2>/dev/null; }
done; sleep 1; done
