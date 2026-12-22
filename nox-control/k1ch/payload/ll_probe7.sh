#!/bin/bash
# live_loop: разведка 7, только чтение (+ подсчёт токенов тестовой строки)
cd /workspace/nox/web/pkg/server || exit 1
for f in _handoff _now_tail; do n=$(grep -n "def $f\b" chat_core.py | cut -d: -f1); if [ -n "$n" ]; then echo "== $f $n"; sed -n "$n,$((n+40))p" chat_core.py | cut -c1-220; else echo "== $f"; grep -rn "_handoff" chat_core.py | grep -E "import|=|def" | head -5; fi; done
grep -nE "^(from|import) .*handoff|_handoff *=|import .*_handoff" chat_core.py | head
echo "== tok"; curl -s -m 8 -H 'Content-Type: application/json' -d '{"model":"nox","messages":[{"role":"user","content":"проверка токенов"}]}' -w ' [%{http_code} %{time_total}]' http://127.0.0.1:6020/v1/chat/completions/input_tokens | head -c 200; echo
P=$(pgrep -f "web/pkg/server/web_server.py" | head -1); echo "pid=$P"; supervisorctl status 2>/dev/null | grep "pid $P,"
