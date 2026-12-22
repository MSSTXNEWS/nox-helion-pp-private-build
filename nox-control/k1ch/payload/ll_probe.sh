#!/bin/bash
# live_loop: разведка, только чтение
cd /workspace/nox || exit 1
P=$(ss -ltnp 2>/dev/null | grep ":8091 " | grep -oE "pid=[0-9]+" | head -1 | cut -d= -f2)
echo "pid=$P cwd=$(readlink /proc/$P/cwd) cmd=$(ps -o args= -p $P | cut -c1-200)"
F=$(find web ops services agent -name web_server.py -o -name chat_core.py 2>/dev/null | grep -v node_modules); echo "$F"; wc -l $F
for f in $F; do echo "=== $f"; grep -nE "api/turn|def |backend|core\.ok|\"ok\"|core_|full_cascade|foreground|import chat_core" $f | head -70 | cut -c1-170; done
echo "== S03"; ls -la state/*.db state/*.sqlite state/*s03* state/*S03* 2>/dev/null | head -30
grep -rhoE "[A-Za-z0-9_/.-]*[sS]03[A-Za-z0-9_.-]*\.(db|sqlite3?)" services ops/api organs/life config 2>/dev/null | sort | uniq -c | head
echo "== restic"; grep -rhE "restic (-r|backup)|RESTIC_REPOSITORY=" bin/nox_restic_dr_helper.sh bin/nox_seed_backup.sh /etc/cron.d/nox_seed_backup 2>/dev/null | grep -viE "pass|key|token" | head; ls -lt state/*backup* state/*restic* logs/*restic* logs/*backup* 2>/dev/null | head
ls -d staging/canon staging/live_loop 2>/dev/null; ls canon | grep -i core
