#!/bin/bash
N=/workspace/nox
echo "== mm err"; tail -c 1200 $N/agent/out/nox_model_manager.err; echo; tail -c 600 $N/agent/out/nox_model_manager.log
echo "== mm lock"; grep -n "flock\|\.lock\|LOCK" $N/ops/nox_manager/*.py | head -8 | cut -c1-190
echo "== procs"; pgrep -af "nox_manager" | head -5 | cut -c1-160
echo "== selfheal"; head -25 $N/ops/selfheal/nox_selfheal.py | cut -c1-170; grep -n "selfheal.off\|\.off" $N/ops/selfheal/nox_selfheal.py | head -5; tail -5 $N/logs/nox_selfheal.log
echo "== svc_selfheal"; grep -A3 "program:nox_svc_selfheal" /etc/supervisor/conf.d/*.conf | head -5 | cut -c1-200
