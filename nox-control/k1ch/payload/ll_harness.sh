#!/bin/bash
S="$(cd "$(dirname "$0")" && pwd)/live_loop"; cd /workspace/nox/staging/live_loop || exit 1
cmp -s $S/harness.py harness.py || cp $S/harness.py harness.py
for m in --nohook "" ; do echo "=== ${m:-с крючком}"; timeout 135 nice -n 5 /workspace/nox/venv/bin/python -B harness.py $m 2>&1 | grep '^{' | cut -c1-600 | head -4; done
