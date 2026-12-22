#!/bin/bash
# live_loop: разведка 6, только чтение
cd /workspace/nox/web/pkg/server || exit 1
n=$(grep -n "def _via_fast_s" chat_core.py | cut -d: -f1); echo "== via_fast_s $n"; sed -n "$n,$((n+135))p" chat_core.py | cut -c1-260
echo "== extra_tail"; grep -n "extra_tail\|def _turn_payload" chat_core.py | cut -c1-200 | head -20
n=$(grep -n "def _turn_payload" chat_core.py | cut -d: -f1); sed -n "$n,$((n+40))p" chat_core.py | cut -c1-220
echo "== ws main"; grep -nE "^class |^def main|__main__|ThreadingHTTPServer|serve_forever|^[a-zA-Z_]+\(\)$|\.start\(\)" web_server.py | cut -c1-200
echo "== cc threads"; grep -nE "^[^ #].*Thread\(|^ *[A-Za-z_.]*Thread\(.*\.start\(\)|^_?[a-z_]+\(\)$" chat_core.py | head -20 | cut -c1-180
echo "== svc"; grep -l "web_server.py" /etc/supervisor/conf.d/*.conf; grep -h -B3 "web_server.py" /etc/supervisor/conf.d/*.conf | grep -E "^\[program|^command" | cut -c1-200
ps -o ppid=,args= -p $(pgrep -f "web/pkg/server/web_server.py" | head -1); ps -o args= -p $(ps -o ppid= -p $(pgrep -f "web/pkg/server/web_server.py" | head -1))
echo "== tok"; curl -s -m 8 -H 'Content-Type: application/json' -d '{"content":"проверка токенов"}' http://127.0.0.1:8104/tokenize | head -c 200; echo; curl -s -m 8 -H 'Content-Type: application/json' -d '{"content":"проверка токенов"}' -w ' [%{http_code} %{time_total}]' http://127.0.0.1:8104/tokenize | tail -c 40; echo
