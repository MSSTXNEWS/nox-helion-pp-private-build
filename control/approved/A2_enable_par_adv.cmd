# A2 (ЖДЁТ СОЗДАТЕЛЯ): включить NOX_PAR_ADV (параллельные советники) вживую. Откат: в state/nox_env.json NOX_PAR_ADV=0 + рестарт мозга (как ниже)
cd /workspace/nox || exit 0
grep -rq NOX_PAR_ADV control_repo/deploy/razum/*.py || { echo "HOLD: флаг NOX_PAR_ADV в коде мозга (control_repo/deploy/razum/*.py) ещё не реализован — включать нечего"; exit 0; }
cp -p state/nox_env.json state/nox_env.json.bak.$(date +%s) 2>/dev/null
python3 -I -c "import json;p='state/nox_env.json';d=json.load(open(p));d['NOX_PAR_ADV']='1';json.dump(d,open(p,'w'),ensure_ascii=False,indent=1);print('NOX_PAR_ADV=1 записан')"
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3; RZ=/workspace/nox/razum; [ -f "$RZ/razum_service.py" ] || RZ=/workspace/nox/deploy/razum
cp -f control_repo/deploy/razum/*.py "$RZ/" 2>/dev/null; fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZ" && nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 < /dev/null & ); sleep 8; curl -s -m8 localhost:8790/health
