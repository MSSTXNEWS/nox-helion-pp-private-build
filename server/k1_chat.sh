W=/workspace/nox/web/pkg/server/web_server.py; wc -l $W
grep -n -E "810[0-9]|812[0-9]|602[0-9]|610[0-9]|8190|UPSTREAM|LLM|def turn|def _turn|/api/turn|поток модели|chat/completions|environ.get" $W | head -60
echo == PING
for p in 8104 8122 8190 6020 6100 8128 8129; do printf "%s: " $p; curl -s -m 40 -w ' [%{http_code} %{time_total}s]' 127.0.0.1:$p/v1/chat/completions -H 'Content-Type: application/json' -d '{"messages":[{"role":"user","content":"Кто ты? Ответь одним предложением по-русски."}],"max_tokens":60}' | head -c 420; echo; done
echo == LOG; ls -t /workspace/nox/logs/*web* /workspace/nox/logs/*cascade* 2>/dev/null | head -4
for f in $(ls -t /workspace/nox/logs/*web* 2>/dev/null | head -1); do grep -iE "error|empty|timeout|Traceback" $f | tail -12 | cut -c1-200; done
