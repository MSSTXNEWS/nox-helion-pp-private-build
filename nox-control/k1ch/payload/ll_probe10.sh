#!/bin/bash
# live_loop: разведка 10, только чтение
for p in 8290 8104 8111 8110; do echo "$p models: $(curl -s -m 6 http://127.0.0.1:$p/v1/models | head -c 250 | tr '\n' ' ')"; ss -ltnp | grep -E ":$p " | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2 | xargs -r -I{} sh -c 'tr "\0" " " </proc/{}/cmdline | cut -c1-260; echo'; done
curl -s -m 60 -H 'Content-Type: application/json' -d '{"model":"x","messages":[{"role":"user","content":"Reply with python code only: def add(a,b)"}],"max_tokens":60}' -w ' [%{http_code} %{time_total}]' http://127.0.0.1:8290/v1/chat/completions | head -c 600; echo
unshare -n true && echo unshare-ok || echo unshare-no; command -v bwrap; id -u; id nobody; command -v setpriv prlimit
