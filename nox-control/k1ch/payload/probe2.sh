#!/bin/bash
R=/workspace/nox
echo "== server src"; ls $R/web/server 2>/dev/null | head; F=$(grep -rlE "def .*turn|/api/turn" $R/web --include=*.py 2>/dev/null | head -3); echo "$F"
for f in $F; do echo "-- $f"; grep -nE "backend|\"mode\"|'mode'|full_cascade|cascade|deep|think" $f | head -40; done
echo "== bus find"; find $R -maxdepth 4 \( -iname "*codec*" -o -iname "*bus*" \) -not -path "*/models/*" -not -path "*/cascade17/*" -not -path "*/node_modules/*" -not -path "*/.git/*" 2>/dev/null | head -30
echo "== modes test"; for m in cascade deep think; do echo "mode=$m"; curl -s -m 90 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -d "{\"conversation_id\":\"probe_m_$m\",\"text\":\"Скажи: готов\",\"message\":\"Скажи: готов\",\"mode\":\"$m\"}" | python3 -c "
import sys,json
for l in sys.stdin:
    try: j=json.loads(l)
    except Exception: continue
    if j.get('t') in ('meta','done'): print({k:j.get(k) for k in ('t','mode','backend','level','levels','fallback','status')})
"; done
