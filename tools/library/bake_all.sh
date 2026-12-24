#!/bin/bash
# every lighting pass, each pair its own turn on the GPU:  tools/library/bake_all.sh [lightmap samples] [vertex samples]
cd "$(dirname "$0")/../.." ; S=${1:-96}; X=${2:-192}
run() { blender -b -P tools/library/bake.py -- "$@" 2>&1 | grep -E "^\[|Error|Traceback"; }; export -f run
for b in 0 1 2 3; do tools/gpu.sh bash -c "run lm $b $S; run vx $b $X"; done
tools/gpu.sh bash -c "run env 96"
.venv/bin/python tools/library/pack.py
