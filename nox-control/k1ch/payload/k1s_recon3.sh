#!/bin/bash
N=/workspace/nox
echo "== mm err"; tail -n 15 $N/agent/out/nox_model_manager.err | cut -c1-300; tail -n 5 $N/agent/out/nox_model_manager.log | cut -c1-300
ls -la $N/ops/nox_manager | head; grep -n "flock\|LOCK\|\.lock" $N/ops/nox_manager/nox_manager_loop.py | head
echo "== stop?"; ls -la $N/channel/STOP /run/nox/STOP $N/STOP 2>&1 | head -3
