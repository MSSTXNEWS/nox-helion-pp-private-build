#!/bin/bash
# Советник грузится НАПРЯМУЮ, но через llama-swap падает (exited prematurely) даже при 25ГБ свободно -> проблема в swap (таймаут/порт).
# Обходим swap: поднимаем советника ОТДЕЛЬНЫМ llama-server на :8192 (места хватает), alias=opus -> brain_boot видит его советником,
# мозг зовёт напрямую. Тело(15ГБ)+советник(18ГБ)=33<48. Фон, лог council_dedic.txt
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)
OUT=/workspace/nox/logs/council_dedic.txt; exec >"$OUT" 2>&1
echo "=== ВЫДЕЛЕННЫЙ СОВЕТНИК $(date -u +%FT%TZ) ==="
echo "свободно VRAM: $(nvidia-smi --query-gpu=memory.free --format=csv,noheader 2>/dev/null)"

M=$(ls -S models/subcores/qwen3-30b-a3b-instruct/*.gguf 2>/dev/null | head -1)
echo "модель советника: $M"
[ -z "$M" ] && { echo "нет файла советника"; exit 1; }

echo "-- освобождаю VRAM: стоп llama-swap + призраки llama-server (тело :8104 сохраняю) --"
BODY_PID=$(ss -lptnH 'sport = :8104' 2>/dev/null | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2)
[ -z "$BODY_PID" ] && BODY_PID=$(fuser 8104/tcp 2>/dev/null | tr -d ' ')
echo "тело(:8104) pid=$BODY_PID — НЕ трогаю"
supervisorctl stop nox_llama_swap 2>/dev/null || true
for pid in $(pgrep -f '/workspace/nox/bin/llama-server'); do
  [ "$pid" = "$BODY_PID" ] && continue
  echo "  kill ghost llama-server pid=$pid ($(nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader 2>/dev/null | awk -F, -v p=$pid '$1+0==p{print $2}'))"
  kill "$pid" 2>/dev/null
done
sleep 5
echo "свободно VRAM после чистки: $(nvidia-smi --query-gpu=memory.free --format=csv,noheader 2>/dev/null)"

echo "-- поднимаю советника отдельным процессом на :8192 (alias=opus) --"
fuser -k 8192/tcp 2>/dev/null; sleep 1
# БЕЗ -ngl: этот билд сам подгоняет слои под свободный VRAM (common_fit_params). С -ngl 999 он пропускает авто-подбор и падает OOM.
setsid nohup "$BIN" -m "$M" --host 127.0.0.1 --port 8192 --alias opus -c 8192 > /workspace/nox/logs/adv8192.log 2>&1 < /dev/null &
echo $! > ops/adv8192.pid
# ждём готовности до 150с (большая модель грузится)
UP=0
for i in $(seq 1 30); do curl -s -m5 http://127.0.0.1:8192/health 2>/dev/null | grep -q '"ok"\|"status"' && { UP=1; break; }; sleep 5; done
if [ "$UP" = 1 ]; then echo "  советник НА :8192 ЖИВ ✅ (прямой процесс, без swap)"; else echo "  советник не поднялся:"; grep -iE 'error|cuda|out of memory|assert|loaded|offloaded' /workspace/nox/logs/adv8192.log | tail -6; fi

echo "-- прямой тест советника :8192 --"
curl -s -m60 http://127.0.0.1:8192/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"opus","messages":[{"role":"user","content":"одно слово: привет"}],"max_tokens":12}' 2>&1 | head -c 300

echo ""
echo "-- мозг видит советника на :8192 (NOX_OPUS_URL) + слияние=opus --"
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_OPUS_URL=http://127.0.0.1:8192 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('  советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
cp -f control_repo/deploy/razum/*.py "$RZDIR/" 2>/dev/null
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_OPUS_URL=http://127.0.0.1:8192 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
echo "-- ТЕСТ СОВЕТА depth=3 --"
A=$(curl -s -m300 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('  path    :',d.get('path'));print('  ОТВЕТИЛИ :',adv.get('answered'));print('  ОТВЕТ   :',(d.get('final') or '')[:400])" 2>/dev/null || { echo '  (сырой)'; printf '%s' "$A" | head -c 400; }
echo "=== ГОТОВО $(date -u +%FT%TZ) === (советник держится на :8192 постоянно)"
