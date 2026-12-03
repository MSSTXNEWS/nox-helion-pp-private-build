#!/bin/bash
# Поднять службу студий (studii_service.py, 127.0.0.1:${NOX_STUDII_PORT:-8791}): supervisor (nox_studii) или nohup-фолбэк; регистрация; /health.
# Идемпотентно. Обучение НЕ включает (TRAIN_OK не создаёт). Вызывается из install.sh и slot7 после setup.
R=${NOX_ROOT:-/workspace/nox}; P=${NOX_STUDII_PORT:-8791}; S="$R/studii"; LOG=$R/logs; mkdir -p "$LOG" "$R/state/services"
[ -f "$S/studii_service.py" ] || S="$(cd "$(dirname "$0")" && pwd)"
PY=$R/venv/bin/python; [ -x "$PY" ] || PY=python3
export NOX_ROOT=$R NOX_STUDII_PORT=$P
H() { curl -s --max-time 3 "http://127.0.0.1:$P/health"; }
MODE=nohup
CONF=$(dirname "$(grep -rl 'nox_llama_swap' /etc/supervisor* "$R" 2>/dev/null | grep -E '\.conf$' | head -1)" 2>/dev/null)
if command -v supervisorctl >/dev/null 2>&1 && supervisorctl status >/dev/null 2>&1; then
  [ -d "$CONF" ] || CONF=/etc/supervisor/conf.d
  if [ -d "$CONF" ] && [ -w "$CONF" ]; then
    cat > "$CONF/nox_studii.conf" <<CFG
[program:nox_studii]
command=$PY $S/studii_service.py
directory=$S
environment=NOX_ROOT="$R",NOX_STUDII_PORT="$P"
autostart=true
autorestart=true
stdout_logfile=$LOG/studii.log
stderr_logfile=$LOG/studii.err
CFG
    supervisorctl reread >/dev/null 2>&1; supervisorctl update >/dev/null 2>&1; supervisorctl restart nox_studii >/dev/null 2>&1 || supervisorctl start nox_studii >/dev/null 2>&1
    MODE=supervisor
  fi
fi
if [ "$MODE" = nohup ]; then
  pkill -f "studii/studii_service.py" 2>/dev/null; sleep 1
  (cd "$S" && nohup "$PY" studii_service.py > "$LOG/studii.log" 2>&1 &)
fi
OUT=""; for i in 1 2 3 4 5 6 7 8; do sleep 1; OUT=$(H); [ -n "$OUT" ] && break; done
if [ -z "$OUT" ] && [ "$MODE" = supervisor ]; then   # supervisor не поднял -> nohup
  MODE=nohup; pkill -f "studii/studii_service.py" 2>/dev/null; (cd "$S" && nohup "$PY" studii_service.py > "$LOG/studii.log" 2>&1 &)
  for i in 1 2 3 4 5 6; do sleep 1; OUT=$(H); [ -n "$OUT" ] && break; done
fi
if [ -n "$OUT" ]; then
  echo "{\"name\":\"studii\",\"url\":\"http://127.0.0.1:$P\",\"port\":$P,\"mode\":\"$MODE\",\"health\":\"/health\",\"ts\":$(date +%s)}" > "$R/state/services/studii.json"
  echo "studii: UP :$P ($MODE) $(echo "$OUT" | "$PY" -c 'import sys,json;d=json.load(sys.stdin);print("ready=",d["ready"],"HOLD=",d["hold"])' 2>/dev/null)"
else
  echo "studii: НЕ поднялась (HOLD), см. $LOG/studii.log"; exit 0
fi
