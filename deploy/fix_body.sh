#!/bin/bash
# Поднять тело/каскад NOX: освободить GPU от саморабаты, перезапустить llama-swap, прогреть тело, проверить чат.
cd /workspace/nox 2>/dev/null || exit 1
PY=python3; [ -x venv/bin/python ] && PY=venv/bin/python
echo "== пауза саморабаты (освобождаю GPU для тела) =="
supervisorctl stop nox_selfwork 2>/dev/null | tail -1
# мягко притормозить докачку, чтобы не мешала (не убиваю, просто пауза если есть)
supervisorctl stop nox_model_manager 2>/dev/null | tail -1
pkill -STOP -f dl_daemon.py 2>/dev/null && echo "докачка приостановлена (возобновлю в конце)"
echo "== перезапуск каскада (llama-swap) =="
supervisorctl restart nox_llama_swap 2>&1 | tail -2 || { pkill -9 -f 'bin/llama-swap'; sleep 4; supervisorctl start nox_llama_swap 2>&1 | tail -2; }
sleep 10
echo "== сколько моделей отдаёт swap :8200 =="
curl -s -m12 localhost:8200/v1/models 2>/dev/null | grep -o '"id"' | wc -l
echo "== прогрев тела :8104 (первая загрузка 35B может занять ~30-90с) =="
T0=$(date +%s)
R=$(curl -s -m180 -X POST localhost:8104/v1/chat/completions -H 'Content-Type: application/json' -d '{"messages":[{"role":"user","content":"Ответь одним словом: тест"}],"max_tokens":16}' 2>&1)
T1=$(date +%s)
echo "тело ответило за $((T1-T0))с, $(printf '%s' "$R" | wc -c) симв; фрагмент:"
printf '%s' "$R" | head -c 220; echo
echo "== проверка здоровья мозга =="
curl -s -m10 localhost:8790/health 2>&1 | head -c 300; echo
echo "== РЕАЛЬНЫЙ вопрос через мозг (/chat, depth=0 быстрый) =="
T0=$(date +%s)
A=$(curl -s -m180 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"что такое сингулярность простыми словами","source":"owner","depth":0}' 2>&1)
T1=$(date +%s)
echo "ответ за $((T1-T0))с:"
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);print('FINAL:',(d.get('final') or '')[:400]);print('path:',d.get('path'),'conf:',d.get('confidence'))" 2>/dev/null || { echo "(сырой ответ)"; printf '%s' "$A" | head -c 400; }
echo "== возобновляю докачку в фоне =="
pkill -CONT -f dl_daemon.py 2>/dev/null && echo "докачка возобновлена"
supervisorctl start nox_model_manager 2>/dev/null | tail -1
echo "FIX_DONE"
