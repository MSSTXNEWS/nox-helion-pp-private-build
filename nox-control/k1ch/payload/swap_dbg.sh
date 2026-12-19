#!/bin/bash
cd /workspace/nox/swap
echo "== reflex conf"; grep ^command= /etc/supervisor/conf.d/nox_role_reflex.conf | cut -c1-200
echo "== reflex test"; curl -s -m 60 http://127.0.0.1:8112/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"bolt","messages":[{"role":"user","content":"ок"}],"max_tokens":8}' | cut -c1-120; echo
echo "== translate yaml"; cat nox_role_translate.yaml
sed 's/8115/x/' nox_role_translate.yaml >/dev/null
nohup /workspace/nox/bin/llama-swap_284/llama-swap -config nox_role_translate.yaml -listen 127.0.0.1:18115 >dbg.log 2>&1 &
P=$!; sleep 2
curl -s -m 60 http://127.0.0.1:18115/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"translator","messages":[{"role":"user","content":"ок"}],"max_tokens":8}' | cut -c1-300; echo
kill $P; sleep 1; pkill -f "llama-swap.*18115"; tail -15 dbg.log | cut -c1-300
