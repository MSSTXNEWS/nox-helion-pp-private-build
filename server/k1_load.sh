#!/bin/bash
# только чтение: мои ли процессы и уважают ли службы роя замок чата
ROOT=/workspace/nox
echo "-- мои"; pgrep -af 'selfloop\.py|swarm_drafts\.py|rz_metrics' | cut -c1-150
echo "-- главный клиент моделей"; p=$(ss -tnp state established 2>/dev/null | grep -E '127\.0\.0\.1:(6020|5930|8104|8122|8190) ' | grep -oE '"python3",pid=[0-9]+' | cut -d= -f2 | sort | uniq -c | sort -rn | awk 'NR==1{print $2}'); [ -n "$p" ] && ps -o pid,ppid,etimes,args -p "$p" | cut -c1-190
echo "-- учитывают замок чата (chat_hold|chat_active)"
grep -lE 'chat_hold|chat_active' $ROOT/services/nox_core/*.py $ROOT/web/pkg/server/web_server.py 2>/dev/null | head -20
for f in nox_canon_247_engine nox_swarm_100ch nox_swarm_247 nox_cascade_draft_recovery; do s=$(supervisorctl pid $f); echo "$f: $(tr '\0' ' ' </proc/$s/cmdline | cut -c1-150)"; done
ls -la --time-style=+%T $ROOT/state/chat_hold* $ROOT/state/chat_active.lock 2>/dev/null
