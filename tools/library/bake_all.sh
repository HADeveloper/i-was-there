#!/bin/bash
# every lighting pass, two normals per turn on the GPU:  tools/library/bake_all.sh [lightmap samples] [vertex samples]
cd "$(dirname "$0")/../.." ; S=${1:-40}; X=${2:-64}
run() { blender -b -P tools/library/bake.py -- "$@" 2>&1 | grep -E "^\[|Error|Traceback"; }; export -f run
tools/gpu.sh bash -c "run lm 0 $S; run vx 0 $X; run env 64"
.venv/bin/python tools/library/pack.py   # good enough to look at while the rest waits its turn
tools/gpu.sh bash -c "run lm 1 $S; run vx 1 $X; run lm 2 $S"
tools/gpu.sh bash -c "run vx 2 $X; run lm 3 $S; run vx 3 $X"
.venv/bin/python tools/library/pack.py
