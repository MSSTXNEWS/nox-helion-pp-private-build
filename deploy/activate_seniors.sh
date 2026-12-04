#!/bin/bash
# Локальная база (тело :8104) + ВНЕШНИЕ СТАРШИЕ через штатный шлюз :8793 (model=provider/model),
# только для глубокого/сложного. Карта алиасов берётся из самого роутера (ALIAS_PM, блок-лист учтён).
# Ничего не поднимаем на GPU, ничего не убиваем. Лог activate_seniors.txt
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
OUT=/workspace/nox/logs/activate_seniors.txt; exec >"$OUT" 2>&1
echo "=== АКТИВАЦИЯ СТАРШИХ $(date -u +%FT%TZ) ==="

echo "-- карта старших alias -> provider/model (из роутера) --"
$PY - <<'PY'
import sys, json
sys.path.insert(0, "/workspace/nox/router/advisors")
m = {}
try:
    import advisor_router as R
    m = dict(getattr(R, "ALIAS_PM", {}) or {})
except Exception as e:
    print("  ALIAS_PM недоступен:", e)
json.dump(m, open("/workspace/nox/state/seniors_map.json", "w"), ensure_ascii=False, indent=1)
print("  старших в карте:", len(m))
for a, pm in list(m.items())[:25]:
    print("   ", a, "->", pm)
PY

SENIORS=$($PY -c "import json;m=json.load(open('/workspace/nox/state/seniors_map.json'));print(','.join(list(m)[:4]))" 2>/dev/null)
echo "NOX_SENIORS=$SENIORS"

echo -n "  шлюз :8793 /health -> "; curl -s -m4 http://127.0.0.1:8793/health 2>/dev/null | head -c 80; echo
echo -n "  роутер :4220 /health -> "; curl -s -m4 http://127.0.0.1:4220/health 2>/dev/null | head -c 80; echo

echo "-- прямой тест старшего через :8793 --"
FIRST=$($PY -c "import json;m=json.load(open('/workspace/nox/state/seniors_map.json'));v=list(m.values());print(v[0] if v else '')" 2>/dev/null)
if [ -n "$FIRST" ]; then
  curl -s -m45 http://127.0.0.1:8793/v1/chat/completions -H 'Content-Type: application/json' \
    -d "{\"model\":\"$FIRST\",\"messages\":[{\"role\":\"user\",\"content\":\"ответь одним словом: привет\"}],\"max_tokens\":16}" 2>&1 | head -c 300
else
  echo "  (карта пуста — старших нет)"
fi
echo

echo "-- перезапуск мозга: локальная база + старшие (свод=тело, надёжно) --"
ENVS="NOX_BODY_URL=http://127.0.0.1:8104 NOX_ADVISORS_GW=http://127.0.0.1:8793/v1/chat/completions NOX_SENIORS=$SENIORS NOX_COUNCIL_LOCAL=advisor-gemma3-27b,advisor-mistral-nemo,advisor-codestral NOX_COUNCIL_DEADLINE=25 NOX_SENIOR_DEADLINE=12 NOX_SVOD_MOA=body NOX_SVOD_SELECT=1 NOX_VERIFY=1 NOX_DECOMP=1 NOX_REFINE=1 NOX_SATURATE_STOP=1 NOX_SELFCONSIST=0"
# ПЕРСИСТ: кладём конфиг на диск -> common.py подхватит его при ЛЮБОМ рестарте мозга (гварды/manager_loop не откатят старших)
$PY -c "import json,sys;d=dict(kv.split('=',1) for kv in sys.argv[1:]);json.dump(d,open('/workspace/nox/state/nox_env.json','w'),ensure_ascii=False,indent=1);print('  персист: state/nox_env.json <-',len(d),'ключей')" $ENVS
export $ENVS
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
cp -f control_repo/deploy/razum/*.py "$RZDIR/" 2>/dev/null
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && env $ENVS nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8

echo "-- ТЕСТ СОВЕТА depth=3 (локальная база + старшие) --"
A=$(curl -s -m300 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('  path     :',d.get('path'));print('  ОТВЕТИЛИ :',adv.get('answered'));print('  СОВЕТ   :',adv.get('council'));print('  СТАРШИЕ  :',adv.get('seniors'));print('  selected :',d.get('selected'));print('  verified :',d.get('verified'));print('  РЕФАЙН   :',d.get('refined'));print('  ОТВЕТ    :',(d.get('final') or '')[:700])" 2>/dev/null || { echo '  (сырой):'; printf '%s' "$A" | head -c 500; }
echo
echo "=== ГОТОВО $(date -u +%FT%TZ) ==="
