#!/bin/bash
# Применить правку common.py (думающие модели: берём reasoning_content + enable_thinking=false) к ЖИВОМУ мозгу и проверить чат.
cd /workspace/nox 2>/dev/null || exit 1
PY=python3; [ -x venv/bin/python ] && PY=venv/bin/python
SRC=/workspace/nox/control_repo/deploy/razum/common.py
[ -f "$SRC" ] || { echo "НЕТ $SRC"; exit 1; }
echo "== ищу живую папку мозга (razum_service.py) =="
RZPY=$(ps -eo args | grep -m1 '[r]azum_service.py' | tr ' ' '\n' | grep 'razum_service.py' | head -1)
if [ -n "$RZPY" ] && [ -f "$RZPY" ]; then RZDIR=$(dirname "$RZPY"); else RZDIR=""; fi
echo "живой razum_service.py: ${RZPY:-не найден}; папка: ${RZDIR:-?}"
# копируем common.py во все вероятные места, где лежит мозг
for d in "$RZDIR" /workspace/nox/razum /workspace/nox/deploy/razum /workspace/nox/control_repo/deploy/razum; do
  [ -n "$d" ] && [ -f "$d/common.py" ] && { cp -f "$SRC" "$d/common.py" && echo "обновил $d/common.py"; }
done
echo "== перезапуск мозга =="
RZNAME=$(supervisorctl status 2>/dev/null | grep -iE 'razum' | awk '{print $1}' | head -1)
if [ -n "$RZNAME" ]; then supervisorctl restart "$RZNAME" 2>&1 | tail -1
else
  # razum не под supervisor: перезапускаем сами из живой папки (как install_razum.sh)
  LIVE="${RZDIR:-/workspace/nox/razum}"; [ -f "$LIVE/razum_service.py" ] || LIVE=/workspace/nox/razum
  pkill -f razum_service.py 2>/dev/null; sleep 1
  mkdir -p /workspace/nox/logs
  ( cd "$LIVE" && nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
  echo "запустил $LIVE/razum_service.py (nohup $PY)"
fi
sleep 7
echo "== здоровье мозга =="
curl -s -m10 localhost:8790/health 2>&1 | head -c 200; echo
echo "== РЕАЛЬНЫЙ вопрос (/chat depth=0 быстрый, enable_thinking=false) =="
T0=$(date +%s)
A=$(curl -s -m180 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"что такое сингулярность, кратко простыми словами","source":"owner","depth":0}' 2>&1)
T1=$(date +%s)
echo "ответ за $((T1-T0))с:"
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);print('FINAL:',(d.get('final') or '(пусто)')[:500]);print('path:',d.get('path'),'conf:',d.get('confidence'))" 2>/dev/null || { echo "(сырой)"; printf '%s' "$A" | head -c 400; }
echo "BRAIN_FIX_DONE"
