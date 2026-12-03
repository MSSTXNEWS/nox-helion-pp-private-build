#!/bin/bash
# hydrate_ram: быстро и идемпотентно кладёт RAM-модели из state/load_map.json в tmpfs (при каждом рестарте). env: NOX_DL_WORKERS NOX_RAMDIR NOX_HYDRATE_DL=1 (дозагрузка через download_all)
R=/workspace/nox; cd "$R" || exit 0; D=$(cd "$(dirname "$0")" && pwd); PY=$R/venv/bin/python; [ -x "$PY" ] || PY=python3
export NOX_RAMDIR="${NOX_RAMDIR:-/dev/shm/nox}" NOX_DL_WORKERS="${NOX_DL_WORKERS:-10}"; mkdir -p state logs
if [ "$(stat -f -c %T "$NOX_RAMDIR" 2>/dev/null)" != "tmpfs" ]; then
  mkdir -p "$NOX_RAMDIR"; AV=$(awk '/MemAvailable/{printf "%d",$2/1048576}' /proc/meminfo); SZ=$(( AV - ${NOX_RAM_HEADROOM_GB:-40} ))
  [ "$SZ" -gt 8 ] && mount -t tmpfs -o size=${SZ}G tmpfs "$NOX_RAMDIR" 2>&1 | tail -1
fi
timeout "${NOX_HYDRATE_TIMEOUT:-1500}" "$PY" "$D/hydrate_ram.py"; RC=$?
[ "$RC" = 10 ] && [ "${NOX_HYDRATE_DL:-0}" = 1 ] && timeout 6h bash "$D/download_all.sh"
exit 0
