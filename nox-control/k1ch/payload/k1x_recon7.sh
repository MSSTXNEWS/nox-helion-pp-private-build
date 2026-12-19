#!/bin/bash
N=/workspace/nox
echo "== safe_handlers"; sed -n 1,45p $N/organs/swarm/safe_handlers.py | cut -c1-210
echo "== 247 inputs"; grep -nE "jsonl|json'|\.json\"|BATCH|QUEUE|queue|def main|def pick|def next|fail|except" $N/organs/swarm/swarm_247_engine.py | head -40 | cut -c1-190
echo "== 247 log fails"; grep -aE "fail|FAIL|Error|error|HOLD" $N/logs/pods/nox_swarm_247.log | tail -12 | cut -c1-260
echo "== lane runner"; supervisorctl status nox_lane_runner; pgrep -af "lane" | head -5 | cut -c1-200; tail -5 $N/logs/nox_lane_runner.log 2>/dev/null | cut -c1-200
