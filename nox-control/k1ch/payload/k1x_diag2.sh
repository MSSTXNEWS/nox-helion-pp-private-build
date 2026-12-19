#!/bin/bash
N=/workspace/nox; R=$N/state/lanes_repo
echo "== model_manager"; supervisorctl status nox_model_manager; tail -c 900 $N/agent/out/nox_model_manager.err | tail -6 | cut -c1-200; tail -c 500 $N/agent/out/nox_model_manager.log | cut -c1-300
echo "== caddy"; ss -ltnp 2>/dev/null | grep caddy | cut -c1-110; 
echo "== autopilot tests"; D=$N/state/k1integ_src363; mkdir -p $D; git -C $R fetch -q origin claude/k1-integration-code && git -C $R archive FETCH_HEAD nox-control/k1integ | tar -x -C $D; (cd $D/nox-control/k1integ/autopilot && timeout 100 $N/venv/bin/python -W ignore -I tests/test_autopilot.py 2>&1 | grep -E "FAIL|ERROR|Error|assert|Ran|OK|failed" | head -14 | cut -c1-220)
echo "== disk"; df -h $N|tail -1; du -sh $N/models/_k1x_incoming $N/build_k1x 2>/dev/null; cat $N/state/k1x_dl/hf_receipts.tsv | cut -c1-170
echo "== gen"; $N/venv/bin/python $N/organs/swarm/ready_task_gen.py status 2>&1 | head -c 800
