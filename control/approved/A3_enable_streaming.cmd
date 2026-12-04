# A3 (ЖДЁТ СОЗДАТЕЛЯ): включить стриминг (NOX_STREAM=1) вживую в мозге и веб-адаптере. Ночью он закреплён =0 (env рестарта). Откат: NOX_STREAM=0 в nox_env.json + повторить.
cd /workspace/nox || exit 0
cp -p state/nox_env.json state/nox_env.json.bak.$(date +%s) 2>/dev/null
python3 -I -c "import json;p='state/nox_env.json';d=json.load(open(p));d['NOX_STREAM']='1';json.dump(d,open(p,'w'),ensure_ascii=False,indent=1);print('NOX_STREAM=1 записан')"
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3; RZ=/workspace/nox/razum; [ -f "$RZ/razum_service.py" ] || RZ=/workspace/nox/deploy/razum
cp -f control_repo/deploy/razum/*.py "$RZ/" 2>/dev/null; fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZ" && NOX_STREAM=1 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 < /dev/null & ); sleep 8
NOX_STREAM=1 timeout 240 bash control_repo/deploy/serve_web_8080.sh 2>&1 | tail -8
curl -s -m8 localhost:8790/health; echo; curl -s -o /dev/null -m5 -w "web:8080 http=%{http_code}\n" localhost:8080/
