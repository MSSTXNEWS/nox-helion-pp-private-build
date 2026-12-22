#!/bin/bash
# live_loop: разведка 3, только чтение кода и конфига маршрута
cd /workspace/nox/web/pkg/server || exit 1
s(){ echo "== $1 $2"; sed -n "$2p" $1 | cut -c1-260; }
sed -n '170,200p' web_server.py; grep -n "_core_health_fast\|/api/core\|core/health\|owner_authenticated(t" web_server.py | head
for f in _k1_fast_ok _fast_ok _cascade_selected; do grep -n "$f" chat_core.py | head -8; done
n=$(grep -n "def _k1_fast_ok" chat_core.py | cut -d: -f1); s chat_core.py "$n,$((n+30))"
s chat_core.py 5620,5640; s chat_core.py 5832,5842; s chat_core.py 5945,6030
F=$(ls foreground_cascade_v1.py /workspace/nox/agent/foreground_cascade_v1.py 2>/dev/null | head -1); [ -z "$F" ] && F=$(find /workspace/nox -name foreground_cascade_v1.py -not -path "*/node_modules/*" | head -1); echo "FGC=$F"
for f in config selected _request_local; do n=$(grep -n "def $f\b" $F | cut -d: -f1); [ -n "$n" ] && s $F "$n,$((n+28))"; done
grep -nE "_PRIVATE *=|CONFIG|foreground_cascade\.v1" $F | head | cut -c1-200
echo "== cfg"; python3 -c 'import json;d=json.load(open("/workspace/nox/config/foreground_cascade.v1.json"));print(json.dumps({k:v for k,v in d.items() if not any(x in k.lower() for x in ("key","token","secret","pass"))},ensure_ascii=False)[:2500])'
echo "== env"; tr '\0' '\n' < /proc/$(pgrep -f web/pkg/server/web_server.py | head -1)/environ | grep -E "^NOX_(CORE|RTE|K1|FGC|CASCADE|STATE|WEB|FAST)[A-Z_]*=" 
for p in 8090 8104 8084 8110 8111 6020; do echo -n "$p=$(curl -s -m 4 -w ' %{http_code}' http://127.0.0.1:$p/health | head -c 80 | tr '\n' ' ')  "; done; echo
curl -s -m 10 http://127.0.0.1:8091/api/status | head -c 500; echo
