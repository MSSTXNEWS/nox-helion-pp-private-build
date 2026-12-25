W=/workspace/nox/web/pkg/server/web_server.py
grep -n -E "api/conv|def .*conv|CONV|conv_dir|jsonl|sqlite" $W | head -30
ls -t /workspace/nox/web/pkg/server/ | head; 
for p in 8128 8121; do echo "== $p"; curl -s -m 20 127.0.0.1:$p/v1/models | head -c 200; echo; done
time curl -s -m 60 127.0.0.1:8128/v1/chat/completions -H 'Content-Type: application/json' -d '{"messages":[{"role":"user","content":"Ответь одним словом: столица Франции?"}],"max_tokens":8}' | head -c 300
