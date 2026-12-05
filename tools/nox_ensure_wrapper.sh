#!/bin/bash
# On-demand обёртка запуска llama-server: nox_ensure_wrapper.sh <cmd> [args...]. Находит -m/--model; если файла нет — докачивает по refetch-манифесту (nox_refetch.py ensure), затем exec cmd.
M=""; prev=""
for a in "$@"; do case "$prev" in -m|--model) M="$a";; esac; prev="$a"; done
[ -z "$M" ] || [ -e "$M" ] || python3 -I /workspace/nox/control_repo/tools/nox_refetch.py ensure "$M" >> /workspace/nox/control_reports/ensure.log 2>&1
exec "$@"
