#!/bin/bash
echo "vram now: $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
supervisorctl status | grep -E "role_|cascade_draft"
t(){ s=$(date +%s.%N); o=$(curl -s -m 120 http://127.0.0.1:$1/v1/chat/completions -H 'Content-Type: application/json' -d "{\"model\":\"$2\",\"messages\":[{\"role\":\"user\",\"content\":\"ок\"}],\"max_tokens\":$3}" | head -c 60); e=$(date +%s.%N); echo "$2 $(echo "$e - $s"|bc)s $o"; }
sleep 45
echo "vram after idle: $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
t 8110 tpro 16; t 8104 nox 200; t 8112 bolt 8; t 8115 translator 8
t 8110 tpro 16; t 8104 nox 200
echo "vram end: $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
