#!/bin/bash
cd /workspace/nox
echo "== chat_busy"; grep -n -B1 -A8 'def chat_busy' organs/swarm/swarm_247_engine.py | cut -c1-200
echo "== who writes lock"; grep -ln 'chat_active.lock' proxy/*.py services/*.py web/pkg/server/*.py 2>/dev/null | head
ls -la --time-style=+%F_%T state/chat_active.lock 2>&1
echo "== reserves"; sed -n 28,36p organs/swarm/swarm_247_engine.py | cut -c1-330
echo "== swarm status"; cat state/swarm/swarm_247_status.json | cut -c1-720; echo; cat state/swarm/channels_100_status.json | cut -c1-340
echo "== cards"; wc -l state/proposals/canon_gap/cards.jsonl state/proposals/contracts/ready_safe_batch.jsonl 2>&1; ls state/omni 2>&1 | head -5
echo "== scaler"; grep -nE 'MAX|max|workers|cpu|target' agent/nox_ops/subagents/scaler.py | head -20 | cut -c1-170
echo "== litellm req"; ss -tn state established '( sport = :8200 )' 2>/dev/null | wc -l
echo "== build_registry"; grep -n 'glob\|hpcc\|vad-web\|def ' features/build_registry.py | head -30 | cut -c1-150
echo "== sizes"; du -sh models/judge/* models/svod/* models/guard/Qwen3Guard-Gen-4B 2>/dev/null
echo "== cfg"; sed -n 1,16p config/llama-swap-canon-v6.yaml | cut -c1-200; cat /etc/supervisor/conf.d/nox_llama_swap.conf | head -4 | cut -c1-200
echo "== nvml"; /workspace/nox/venv_pkg/bin/python -c "import pynvml" 2>&1 | tail -1; nvidia-smi --query-gpu=temperature.gpu,utilization.gpu --format=csv,noheader
