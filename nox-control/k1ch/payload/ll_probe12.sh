#!/bin/bash
ls -l /workspace/nox/models/cascade17/EXTRA/Flint-v1.1-Q4_K_M.gguf | awk '{print "flint bytes",$5}'; nproc; cat /proc/loadavg
curl -s -m 250 -H 'Content-Type: application/json' -d '{"model":"flint","messages":[{"role":"user","content":"Python: def add(a,b). Code only."}],"max_tokens":40,"chat_template_kwargs":{"enable_thinking":false}}' -w '\n[%{http_code} %{time_total}s]' http://127.0.0.1:8290/v1/chat/completions | python3 -c 'import sys;d=sys.stdin.read();print(d[-900:])'
cat /proc/loadavg; ps -eo pcpu,etimes,args --sort=-pcpu | head -6 | cut -c1-150
