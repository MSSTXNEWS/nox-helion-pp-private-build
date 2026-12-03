#!/bin/bash
# Обновить топологию из swap и проверить, зовёт ли глубокий режим советников.
cd /workspace/nox 2>/dev/null || exit 1
PY=venv/bin/python; [ -x "$PY" ] || PY=python3
export NOX_BODY_URL="${NOX_BODY_URL:-http://127.0.0.1:8104}"
echo "== swap отдаёт =="
curl -s -m10 localhost:8200/v1/models | $PY -c "import sys,json;d=json.load(sys.stdin).get('data',[]);print(len(d),'моделей:',', '.join(x['id'] for x in d))" 2>/dev/null
echo "== brain_boot: пересканировать топологию из swap =="
$PY control_repo/deploy/razum/brain_boot.py 2>&1 | tail -4
echo "== топология: советники =="
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('UP  :',[k for k,v in a.items() if v.get('status')=='up']);print('DOWN:',[k for k,v in a.items() if v.get('status')!='up'])" 2>/dev/null
echo "== рестарт мозга, чтобы подхватил топологию (тело напрямую) =="
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd razum && NOX_BODY_URL="$NOX_BODY_URL" nohup python3 razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 7
echo "== ТЕСТ /chat depth=3 (Совет) — какие советники ответили =="
A=$(curl -s -m200 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"что такое сознание простыми словами","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json
d=json.load(sys.stdin)
print('path  :',d.get('path'))
adv=d.get('advisors') or {}
print('спрошены:',adv.get('asked'))
print('ответили:',adv.get('answered'))
print('ranking :',[r[0] for r in (d.get('ranking') or [])][:6])
print('FINAL   :',(d.get('final') or '')[:400])" 2>/dev/null || { echo '(сырой ответ)'; printf '%s' "$A" | head -c 400; }
echo "COUNCIL_TEST_DONE"
