#!/bin/bash
N=/workspace/nox
echo "== llama-swap procs"; pgrep -af llama-swap | cut -c1-250
echo "== confs"; ls -la $N/swap $N/state/swap $N/swap/conf_backup 2>/dev/null | cut -c1-140 | head -50
echo "== live cfg keys"; for f in $N/state/swap/llama-swap.yaml $N/swap/llama-swap.yaml; do echo "-- $f"; grep -nE "^  [a-zA-Z0-9_.-]+:$|ttl|^healthCheck|^startPort|^logLevel" $f | head -40; done
echo "== ports"; (ss -ltnp 2>/dev/null | awk '{print $4,$6}' | grep -E ":(81|82|83|84|85|86)[0-9]{2}" | head -40)
echo "== supervisor"; supervisorctl status 2>/dev/null | cut -c1-90 | head -60
echo "== health"; for p in 8200 8290 8121 8081 8082; do echo "$p $(curl -s -m 4 -o /dev/null -w %{http_code} http://127.0.0.1:$p/health)"; done
echo "== llama bin"; ls -la $N/bin/llama-server* | cut -c1-120; $N/bin/llama-server --version 2>&1 | head -2
