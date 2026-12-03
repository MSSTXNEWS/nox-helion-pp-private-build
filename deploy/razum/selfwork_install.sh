#!/usr/bin/env bash
# Ставит службу nox_selfwork (саморабота NOX на своих код-моделях). Идемпотентно. Живое не трогает: только новые файлы в $R/razum + state/selfwork.
# Супервизор: supervisord (если есть) иначе nohup-цикл с автоперезапуском. Обучение НЕ включает.
set -u
R=/workspace/nox; S=$R/razum; D="$(cd "$(dirname "$0")" && pwd)"; mkdir -p $S $R/logs $R/state/selfwork
for f in selfwork.py common.py reflex.py; do [ -f $S/$f ] && cmp -s $D/$f $S/$f || { [ -f $S/$f ] && cp -a $S/$f $S/$f.bak.$(date +%s); cp -f $D/$f $S/$f; }; done
export NOX_ROOT=$R
if command -v supervisorctl >/dev/null 2>&1 && [ -d /etc/supervisor/conf.d ]; then
  cat > /etc/supervisor/conf.d/nox_selfwork.conf <<C
[program:nox_selfwork]
command=python3 $S/selfwork.py serve
environment=NOX_ROOT="$R"
autostart=true
autorestart=true
startretries=999
stdout_logfile=$R/logs/selfwork.out
redirect_stderr=true
C
  supervisorctl reread >/dev/null; supervisorctl update >/dev/null; supervisorctl restart nox_selfwork 2>&1 | tail -1
else
  pkill -f "selfwork_loop" 2>/dev/null; pkill -f "razum/selfwork.py serve" 2>/dev/null; sleep 1
  nohup bash -c 'exec -a selfwork_loop bash -c "while true; do NOX_ROOT='$R' python3 '$S'/selfwork.py serve; sleep 5; done"' > $R/logs/selfwork.out 2>&1 &
  echo "nox_selfwork: nohup-супервизор запущен"
fi
