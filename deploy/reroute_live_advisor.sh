#!/bin/bash
# Советник УЖЕ живёт на :8097 (Qwen3.6-35B-A3B, держат гварды). Не поднимаем ничего нового, не убиваем:
# просто направляем мозг opus->:8097 и слияние=opus. Логи reroute_live.txt
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
OUT=/workspace/nox/logs/reroute_live.txt; exec >"$OUT" 2>&1
echo "=== REROUTE -> живой советник :8097 $(date -u +%FT%TZ) ==="

echo "-- прямой тест :8097 (одно слово) --"
curl -s -m60 http://127.0.0.1:8097/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"ответь одним словом: привет"}],"max_tokens":16}' 2>&1 | head -c 300
echo

echo "-- мозг: opus -> :8097, пул=opus+body, слияние=opus --"
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_OPUS_URL=http://127.0.0.1:8097 \
       NOX_COUNCIL_POOL="opus,body" NOX_VRAM_GB=40 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus \
       NOX_SVOD_SELECT=1 NOX_SELFCONSIST=3 NOX_VERIFY=1 NOX_DECOMP=1 NOX_REFINE=1
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('  советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null

RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
cp -f control_repo/deploy/razum/*.py "$RZDIR/" 2>/dev/null
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_OPUS_URL=http://127.0.0.1:8097 NOX_COUNCIL_POOL="opus,body" NOX_VRAM_GB=40 \
   NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus NOX_BODY_URL=http://127.0.0.1:8104 \
   NOX_SVOD_SELECT=1 NOX_SELFCONSIST=3 NOX_VERIFY=1 NOX_DECOMP=1 NOX_REFINE=1 \
   nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8

echo "-- ТЕСТ СОВЕТА depth=3 --"
A=$(curl -s -m300 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('  path       :',d.get('path'));print('  ОТВЕТИЛИ   :',adv.get('answered'));print('  РАЗЛОЖИЛ   :',(d.get('decomp') or '')[:160]);print('  selected   :',d.get('selected'));print('  selfconsist:',d.get('selfconsist'));print('  verified   :',d.get('verified'));print('  РЕФАЙН     :',d.get('refined'));print('  ОТВЕТ      :',(d.get('final') or '')[:700])" 2>/dev/null || { echo '  (сырой ответ):'; printf '%s' "$A" | head -c 500; }
echo
echo "=== ГОТОВО $(date -u +%FT%TZ) ==="
