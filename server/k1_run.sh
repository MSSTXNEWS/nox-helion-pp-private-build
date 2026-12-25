#!/bin/bash
# Запуск и сводка NOX: каскад (замер), самодописание (запустить, если стоит), службы. Отчёт уходит в 03_BUS.
ROOT=${NOX_ROOT:-/workspace/nox}; R=$ROOT/state/lanes_repo; REF=refs/remotes/cl/apk; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP /run/nox/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
O=/tmp/nox_run.txt
{
pgrep -af 'selfloop\.py' >/dev/null || git -C $R show $REF:server/k1_selfloop.sh | bash | tail -25
echo "== каскад"
python3 - <<'PY'
import json,urllib.request
try:
    b=json.dumps({'query':'Как NOX за месяц стать умнее? Причины, риски, план.','force_deep':True}).encode()
    c=json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8126/v1/true_cascade',b,{'Content-Type':'application/json'}),timeout=30))
    print(c.get('mode'),'веток',len(c.get('branches_used') or []),'из 4, мс',c.get('ms'))
    for k,v in (c.get('branches_diag') or {}).items(): print(' ',k,v.get('ok'),v.get('ms'),v.get('err') or '')
except Exception as e: print('каскад: ошибка',e)
PY
echo "== самодописание"; pgrep -af 'selfloop\.py' || echo "НЕ работает"
tail -5 staging/selfloop/selfloop.out.log 2>/dev/null
echo "== службы не в работе"; supervisorctl status 2>/dev/null | grep -v RUNNING || echo "все RUNNING"
} 2>&1 | tee $O
CFG=secrets/drive_media_gdrive.conf; REM=$(rclone --config $CFG listremotes 2>/dev/null | head -1)
rclone --config $CFG --drive-root-folder-id 1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH copyto $O "${REM}TO_OM-AI-004 — OM-AI-001 — запуск $(date +%H%M).txt" 2>/dev/null && echo "отправлено на Диск" || echo "на Диск НЕ отправлено"
echo "== КОНЕЦ"
