#!/bin/bash
# live_loop: разведка 4, только чтение
cd /workspace/nox/web/pkg/server || exit 1
sed -n '796,812p' web_server.py | cut -c1-240
for f in _via_fast _incognito _flag_on; do n=$(grep -n "def $f\b" chat_core.py | cut -d: -f1); echo "== $f $n"; sed -n "$n,$((n+12))p" chat_core.py | cut -c1-240; [ $f = _via_fast ] && sed -n "$n,$((n+120))p" chat_core.py | grep -nE "8104|HTTPConnection|_v102_slot|\"/v1|CORE" | head; done
ls /workspace/nox/state/ | grep -E "^chat_|fastall"; ls -la /workspace/nox/state/orch/OWNER_ACTIVE
grep -n "def _flag_on" -A4 chat_core.py | head; grep -rn "8090" web_server.py | head -5
sha256sum web_server.py chat_core.py
ls -la /workspace/nox/canon | grep -iE "v10|core" ; ls -la /workspace/nox/staging/canon | head
