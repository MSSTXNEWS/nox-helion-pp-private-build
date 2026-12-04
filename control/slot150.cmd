#!/bin/bash
# slot150 — READ-ONLY diagnostics. No writes, no restarts, no money/delete/train.
echo "=== NOX DIAG $(date -u +%FT%TZ) ==="
echo "--- supervisorctl status ---"
supervisorctl status 2>&1 || true
echo "--- listening ports (nox) ---"
ss -ltnp 2>/dev/null | grep -E ':(8080|8104|8790|8793|8301|8302|8303|8304|8305|8306|8307|8308|8309|8796|8888|8899)' || echo "ss: none/!avail"
echo "--- /health probes ---"
for p in 8104 8790 8793 8080 8301 8302 8303 8304 8305 8306 8307 8308 8309; do
  printf "port %s: " "$p"; curl -s -m 3 "http://127.0.0.1:$p/health" 2>&1 | head -c 200; echo
done
echo "--- llama-swap / council ---"
supervisorctl status nox_llama_swap 2>&1 || true
for f in /workspace/nox/logs/llama_swap*.log /workspace/nox/logs/*swap*.log; do
  [ -f "$f" ] && { echo "== $f =="; tail -n 20 "$f" 2>&1; }
done
echo "--- FATAL services (stderr tails) ---"
for s in nox_code_lanes nox_dpo5_daily nox_nano_b1 nox_self_build nox_ui_fleet25 nox_ui_micro_15b nox_ui_micro_15b_b; do
  echo "== $s =="; supervisorctl tail -2000 "$s" stderr 2>&1 | tail -n 12 || true
done
echo "--- GPU ---"
nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader 2>&1 || echo "nvidia-smi !avail"
echo "--- disk / ram ---"
df -h /workspace 2>&1 | tail -1
free -g 2>&1 | head -2
echo "--- selfwork staging ---"
for f in /workspace/nox/state/selfwork/out/holds.json /workspace/nox/state/selfwork/out/queue.json /workspace/nox/state/answer_style_status.json; do
  [ -f "$f" ] && { echo "== $f =="; head -c 400 "$f" 2>&1; echo; } || echo "missing: $f"
done
echo "=== END DIAG ==="
