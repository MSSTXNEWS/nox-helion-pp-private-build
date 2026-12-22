#!/bin/bash
cd /workspace/nox/staging/live_loop && timeout 260 nice -n 5 /workspace/nox/venv/bin/python -B harness.py 2>&1 | tail -c 9000
