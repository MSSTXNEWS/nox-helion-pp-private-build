#!/bin/bash
N=/workspace/nox; F=$N/ops/nox_manager/nox_manager_loop.py
sed -n 1195,1203p $F | cut -c1-200
grep -nE "lock = |lock=|\.lock|LOCK_PATH|manager.lock|open\(.*lock" $F | head -8 | cut -c1-170
for l in $(find $N/state $N/run $N/ops/nox_manager -maxdepth 2 -name "*manager*.lock" -o -maxdepth 2 -name "*.lock" 2>/dev/null | head -12); do echo "$l holders: $(fuser $l 2>/dev/null | tr '\n' ' ')"; done
pgrep -af "nox_manager|manager_loop" | cut -c1-160 | head
