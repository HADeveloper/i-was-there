#!/bin/bash
# shoot.sh SHEET spec spec ...  -> $TMPDIR/SHEET.png
cd "$(dirname "$0")/../../.."; s=$1; shift; DOORS=${DOORS-guest_door:1} node tools/world/town/shoot.mjs "$@"; .venv/bin/python tools/world/town/sheet.py tools/world/town/shots/_$s.png $(for a in "$@"; do echo ${a%%@*}; done)
