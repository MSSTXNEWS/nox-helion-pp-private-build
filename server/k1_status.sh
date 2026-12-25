#!/bin/bash
# Только чтение: сколько задач сделал рой и почему веб-чат идёт мимо каскада. Отчёт в 03_BUS.
ROOT=${NOX_ROOT:-/workspace/nox}; cd "$ROOT" || exit 1; O=/tmp/nox_status.txt
{
echo "== рой"; python3 - <<'PY'
import json,collections,os,time
r='/workspace/nox/staging'
try:
    t=json.load(open(r+'/state/ledger.json',encoding='utf-8')).get('tasks',{})
    print('по статусам:',dict(collections.Counter(x.get('status') for x in t.values())))
except (OSError,ValueError) as e: print('нет журнала:',e)
print('файлов в очереди:',len(os.listdir(r+'/queue')) if os.path.isdir(r+'/queue') else 0)
PY
pgrep -af 'selfloop\.py --loop' || echo "цикл НЕ работает"; tail -8 staging/selfloop/selfloop.err.log 2>/dev/null
echo "== веб-сервер"; supervisorctl status nox_web_server
P=$(supervisorctl pid nox_web_server); tr '\0' ' ' < /proc/$P/cmdline; echo; echo "папка: $(readlink /proc/$P/cwd)"
F=$(grep -rlI "API панели S2 не подключено" $ROOT --include=*.py --exclude-dir=models --exclude-dir=staging 2>/dev/null | head -3); echo "$F"
for f in $F; do echo "== $f"; grep -nE "def |/api/turn|/api/nox|S2|S1|8126|true_cascade|fast|deep|GLM" "$f" | grep -viE "key|token|secret|passw" | head -90; done
} 2>&1 | cut -c1-200 | tee $O
CFG=secrets/drive_media_gdrive.conf; REM=$(rclone --config $CFG listremotes 2>/dev/null | head -1)
rclone --config $CFG --drive-root-folder-id 1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH copyto $O "${REM}TO_OM-AI-004 — OM-AI-001 — статус $(date +%H%M).txt" 2>/dev/null && echo "отправлено на Диск" || echo "на Диск НЕ отправлено"
echo "== КОНЕЦ"
