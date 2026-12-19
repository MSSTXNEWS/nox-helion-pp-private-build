#!/bin/bash
cd /workspace/nox; P=/workspace/nox/venv_pkg/bin
echo "### rollback json-repair (llm-guard pin)"; $P/pip install -q --no-input json-repair==0.44.1 2>&1|tail -2; $P/pip list 2>/dev/null|grep -i json.repair; $P/pip check 2>&1|grep -i 'json\|llm-guard'|head -3
echo "### guard"; curl -s -m 4 -o /dev/null -w "8121 %{http_code}\n" localhost:8121/health; curl -s -m 4 -o /dev/null -w "8120 %{http_code}\n" localhost:8120/health
echo "### scaler.status"; head -c 1300 state/nox_subagents/scaler.status.json
echo; echo "### flint smoke (bg)"
cat > /tmp/flint_smoke.sh <<'S'
s=$(date +%s); curl -s -m 170 localhost:8290/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"flint","messages":[{"role":"user","content":"Say OK"}],"max_tokens":6}' | head -c 500; echo; echo "elapsed=$(( $(date +%s)-s ))s"; curl -s -m 5 localhost:8290/running | head -c 300; echo; nvidia-smi --query-gpu=memory.free --format=csv,noheader
S
nohup nice -n 19 bash /tmp/flint_smoke.sh > /workspace/nox/logs/inv_flint_smoke.log 2>&1 &
echo started
