#!/bin/bash
# Без перезаписи конфига и без рестарта swap. Ждём готовности llama-swap, проверяем маршрут модели,
# прогреваем ОДНОГО советника (первый вызов грузит ~18ГБ, это долго), затем топология+мозг+тест Совета.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3

echo "== 1) жду готовности llama-swap (до 60с), печатаю список моделей =="
for i in $(seq 1 20); do
  N=$(curl -s -m5 http://127.0.0.1:8200/v1/models 2>/dev/null | $PY -c "import sys,json;print(len(json.load(sys.stdin).get('data',[])))" 2>/dev/null || echo 0)
  [ "${N:-0}" -ge 8 ] && break; sleep 3
done
curl -s -m8 http://127.0.0.1:8200/v1/models | $PY -c "import sys,json;d=json.load(sys.stdin).get('data',[]);print(len(d),'моделей:',', '.join(x['id'] for x in d))" 2>/dev/null

echo "== 2) ЗАПИСЬ adv-qwen3-30b-a3b в конфиге (есть ли proxy/cmd?) =="
$PY -c "import yaml,json;m=yaml.safe_load(open('serve/llama-swap.yaml')).get('models',{});print(json.dumps(m.get('adv-qwen3-30b-a3b','НЕТ В КОНФИГЕ'),ensure_ascii=False,indent=1))"

echo "== 3) ПРОГРЕВ советника adv-qwen3-30b-a3b (2 попытки по 220с — первый вызов грузит модель) =="
for try in 1 2; do
  echo "  попытка $try..."
  R=$(curl -s -m220 -w '\n__HTTP %{http_code} %{time_total}s' http://127.0.0.1:8200/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"adv-qwen3-30b-a3b","messages":[{"role":"user","content":"ответь одним словом: привет"}],"max_tokens":16}' 2>&1)
  echo "$R" | tail -c 400
  echo "$R" | grep -q '__HTTP 200' && { echo "  -> СОВЕТНИК ЗАГРУЗИЛСЯ ✅"; break; }
  echo "  (не 200; смотрю stderr модели)"; supervisorctl tail -5000 nox_llama_swap stdout 2>/dev/null | grep -iE 'error|cuda|out of memory|assert|abort|failed|loading model|llama_model_load' | tail -8
  sleep 3
done

echo "== 4) топология (теперь модель прогрета) + мозг (реалистичный VRAM) + тест Совета =="
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=220 NOX_SVOD_GRACE=50
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=220 NOX_SVOD_GRACE=50 NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
A=$(curl -s -m300 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path    :',d.get('path'));print('ОТВЕТИЛИ :',adv.get('answered'));print('ОТВЕТ   :',(d.get('final') or '')[:280])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 280; }
echo "WARM_DONE"
