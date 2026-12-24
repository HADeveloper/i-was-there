#!/bin/bash
# Makes all missing pictures for the given stories, a few per turn in the GPU queue so other jobs get in.
cd "$(dirname "$0")/.."
for s in "$@"; do
  while :; do
    tools/gpu.sh ~/.local/share/uv/tools/mflux/bin/python -u tools/make_art.py "$s" --limit 5 2>&1 | grep --line-buffered -E "^[a-z]+/|jesus|done|limit|Error|error"
    [ "${PIPESTATUS[0]}" = 3 ] || break
  done
done
