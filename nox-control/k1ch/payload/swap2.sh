#!/bin/bash
cd /workspace/nox
./bin/llama-swap --version 2>&1 | head -2
echo "== who starts roles"; for d in ops/nox_manager organs/swarm agent/nox_ops; do [ -d $d ] && timeout 10 grep -rIl --include=*.py "nox_role_\|8104\|nox_cascade_draft" $d 2>/dev/null | head -8; done
echo "== supervisor"; supervisorctl status 2>/dev/null | grep -i -E "role|cascade|manager|proxy|swap|ensure|watch"
echo "== litellm aliases"; grep -n "api_base\|model_name" proxy/config.yaml | head -30
echo "== test swap mechanics (CPU model, port 18112, ttl 15s)"
mkdir -p swap; cat > swap/test.yaml <<Y
healthCheckTimeout: 120
models:
  t:
    cmd: /workspace/nox/bin/llama-server --host 127.0.0.1 --port 18112 -m /workspace/nox/models/cascade17/A2/NVIDIA-Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf -ngl 0 -c 2048 --parallel 1 -t 4 --jinja --load-mode mmap
    proxy: http://127.0.0.1:18112
    ttl: 15
Y
nohup ./bin/llama-swap -config swap/test.yaml -listen 127.0.0.1:18300 >swap/test.log 2>&1 &
SP=$!; sleep 2
s=$(date +%s.%N); curl -s -m 100 http://127.0.0.1:18300/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"t","messages":[{"role":"user","content":"hi"}],"max_tokens":4}' | cut -c1-160; e=$(date +%s.%N); echo "cold $(echo "$e - $s"|bc)"
pgrep -f "port 18112" >/dev/null && echo "loaded" || echo "not loaded"
sleep 25; pgrep -f "port 18112" >/dev/null && echo "STILL loaded" || echo "unloaded after ttl"
s=$(date +%s.%N); curl -s -m 100 http://127.0.0.1:18300/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"t","messages":[{"role":"user","content":"hi"}],"max_tokens":4}' | cut -c1-80; e=$(date +%s.%N); echo "reload $(echo "$e - $s"|bc)"
kill $SP; sleep 2; pkill -f "port 18112"; echo done
