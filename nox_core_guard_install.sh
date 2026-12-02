#!/bin/bash
# NOX core-guard installer: ставит сторож ядра как supervisor-службу (проверяет всё, поднимает всё, откатывает краши ядра).
cd /workspace/nox || exit 1
echo "=== NOX core-guard: установка сторожа ядра ==="
mkdir -p ops state/progress/core_guard
curl -fsSL https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/ops-activate/nox_core_guard.py -o ops/nox_core_guard.py \
  || { echo "ABORT: не скачал guard (нет сети?)"; exit 1; }
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=$(command -v python3)
"$PY" -I -c "import py_compile; py_compile.compile('/workspace/nox/ops/nox_core_guard.py', doraise=True)" \
  && echo "guard compiles OK ($PY)" || { echo "ABORT: guard не компилируется"; exit 1; }
CONFDIR=$(dirname "$(grep -rl "program:nox_" /etc /workspace 2>/dev/null | head -1)" 2>/dev/null)
[ -d "$CONFDIR" ] || CONFDIR=/etc/supervisor/conf.d
mkdir -p "$CONFDIR"
printf '%s\n' '[program:nox_core_guard]' "command=$PY -I /workspace/nox/ops/nox_core_guard.py" 'autostart=true' 'autorestart=true' 'startsecs=5' 'startretries=1000000' 'stdout_logfile=/workspace/nox/state/progress/core_guard/guard.out' 'stderr_logfile=/workspace/nox/state/progress/core_guard/guard.err' > "$CONFDIR/nox_core_guard.conf"
pkill -f nox_core_guard.py 2>/dev/null
supervisorctl reread && supervisorctl update
supervisorctl start nox_core_guard 2>/dev/null
sleep 3
echo "--- статус ---"; supervisorctl status nox_core_guard
echo "Снимок рабочего ядра снимется за ~20с. Алерты сторожа: state/progress/core_guard/alerts.jsonl"
echo "Выключить при ручной правке ядра: touch state/nox_core_guard.off  (вернуть: rm state/nox_core_guard.off)"
echo "=== ГОТОВО: сторож ядра поставлен ==="
