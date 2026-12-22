#!/bin/bash
PYTHONDONTWRITEBYTECODE=1 timeout 290 nice -n 10 python3 -I -B /workspace/nox/staging/live_loop/swarm_selfwrite.py --staging-test 2>&1 | tail -c 9000
