#!/bin/bash
# Brings ../i-was-there-stable (its own server on 5220) to the last commit, so tests never meet a half-saved file.
cd "$(dirname "$0")/../../i-was-there-stable" && git checkout -q --detach "$(git -C ../i-was-there rev-parse HEAD)" && git log --oneline -1
