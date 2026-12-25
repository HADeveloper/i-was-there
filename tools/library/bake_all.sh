#!/bin/bash
# every lighting pass, in three turns on the GPU:  tools/library/bake_all.sh [lightmap samples] [vertex samples]   FIRST=1 puts only the first turn at the head of the queue
cd "$(dirname "$0")/../.."; S=${1:-36}; X=${2:-64}; T=tools/library/bake_turn.sh
GPU_FIRST=$FIRST tools/gpu.sh $T "lm 0 $S" "vx 0 $X" "env 64" && .venv/bin/python tools/library/pack.py   # good enough to look at while the rest waits its turn
tools/gpu.sh $T "lm 1 $S" "vx 1 $X" "lm 2 $S" && tools/gpu.sh $T "vx 2 $X" "lm 3 $S" "vx 3 $X" && .venv/bin/python tools/library/pack.py
