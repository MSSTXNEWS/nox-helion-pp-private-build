#!/bin/bash
# Единая команда: диагностика и перезапуск канала, затем plan и сводка (только чтение, кроме перезапуска nox_drive_channel).
B="https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/claude/k1-status-20261217/nox-control/komplektatsiya"
echo "=== 1. хвост лога канала"; supervisorctl tail -3000 nox_drive_channel stderr 2>&1 | tail -15
echo "=== 2. перезапуск канала"; supervisorctl restart nox_drive_channel 2>&1
echo "=== 3. plan"; curl -fsSL "$B/run.sh?t=$(date +%s)" | bash -s plan 2>&1 | tail -45
echo "=== 4. итоги для Claude"
cd /workspace/nox/channel 2>/dev/null && python3 - <<'PY'
import json,os
p=json.load(open('recomplect_plan.json'))
print({k:p[k] for k in ('free_now_gib','download_need_gib','free_after_purge_gib','fits','unresolved')})
print('KEEP',[(k['path'],k['gib']) for k in p['keep']])
print('REMOVE',[(r['path'],r['gib']) for r in sorted(p['remove_candidates'],key=lambda x:-x['gib'])])
r=json.load(open('recomplect_resolve.json'))
for role in ('A1','A2','SEARCH'):
    print(role,[x['repo'] for x in r.get(role,[])])
PY
echo "=== конец"
