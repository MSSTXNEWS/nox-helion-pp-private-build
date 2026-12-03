#!/bin/bash
# VRAM забит на 42ГБ, свободно 6ГБ -> советник (17.5ГБ) не влезает. Находим, КТО держит карту, оставляем ТОЛЬКО тело (:8104),
# освобождаем остальное (зомби-llama, flux/comfy/studii), и грузим советника в освободившееся место.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)

echo "== 1) КТО держит VRAM сейчас (pid, память, имя) =="
nvidia-smi --query-compute-apps=pid,used_memory,process_name --format=csv,noheader 2>/dev/null

echo "== 2) PID тела (слушает :8104) — его НЕ трогаем =="
BODYPID=$(ss -lptnH 'sport = :8104' 2>/dev/null | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2)
[ -z "$BODYPID" ] && BODYPID=$(fuser 8104/tcp 2>/dev/null | tr -d ' ')
SWAPPID=$(pgrep -f 'bin/llama-swap' | head -1)
echo "тело pid=$BODYPID  swap-менеджер pid=$SWAPPID (их бережём; дети swap выгрузятся сами)"

echo "== 3) освобождаю VRAM: глушу всё на карте, КРОМЕ тела и swap-менеджера =="
for pid in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null); do
  [ "$pid" = "$BODYPID" ] && { echo "  оставляю тело $pid"; continue; }
  nm=$(ps -p "$pid" -o comm= 2>/dev/null)
  # дети llama-swap (советники) пусть уходят через swap, но если висят зомби — снимем
  echo "  освобождаю pid=$pid ($nm)"; kill "$pid" 2>/dev/null
done
sleep 4
# добить известных GPU-потребителей студий/картинок, если остались
pkill -9 -f 'flux|comfy|ACE-Step|gigaam|whisper|stable|diffus' 2>/dev/null; sleep 3
echo "VRAM после очистки:"; nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader 2>/dev/null

echo "== 4) swap заново (чистый конфиг с советниками, без --no-mmap/-fa) =="
# тело уцелело? если BODYPID пуст — тело могло выпасть, поднимаем здоровье
curl -s -m5 http://127.0.0.1:8104/health >/dev/null 2>&1 && echo "тело :8104 живо" || echo "ВНИМАНИЕ: тело :8104 не отвечает (проверю)"
supervisorctl restart nox_llama_swap 2>/dev/null; sleep 6

echo "== 5) прямой запуск A3B советника (теперь место есть?) =="
M=$(ls -S models/subcores/qwen3-30b-a3b-instruct/*.gguf 2>/dev/null | head -1)
timeout 70 "$BIN" -m "$M" --host 127.0.0.1 --port 8137 -c 4096 -ngl 999 >/tmp/adv2.log 2>&1 &
sleep 50
if curl -s -m8 http://127.0.0.1:8137/health >/dev/null 2>&1; then echo "ПРЯМОЙ ЗАПУСК: ✅ СОВЕТНИК ЗАГРУЗИЛСЯ"; else echo "ПРЯМОЙ ЗАПУСК: ❌"; grep -iE 'out of memory|cudaMalloc|error|free device' /tmp/adv2.log | tail -8; fi
fuser -k 8137/tcp 2>/dev/null; sleep 3

echo "== 6) топология + мозг (VRAM=24) + тест Совета =="
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=220 NOX_SVOD_GRACE=50
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=220 NOX_SVOD_GRACE=50 NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
A=$(curl -s -m300 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path    :',d.get('path'));print('ОТВЕТИЛИ :',adv.get('answered'));print('ОТВЕТ   :',(d.get('final') or '')[:280])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 280; }
echo "FIX_VRAM_DONE"
