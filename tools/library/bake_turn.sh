#!/bin/bash
# several bake stages in one turn on the GPU:  tools/gpu.sh tools/library/bake_turn.sh "lm 0 36" "vx 0 64"
cd "$(dirname "$0")/../.."; set -o pipefail; R=0
for a in "$@"; do blender -b -P tools/library/bake.py -- $a 2>&1 | grep -E "^\[|Error|Traceback" || R=1; done; exit $R
