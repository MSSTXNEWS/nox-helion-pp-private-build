#!/bin/bash
# download_all: идемпотентная параллельная докачка ВСЕХ моделей карты (RAM для stream_ok, диск для остальных). Ничего не удаляет.
# env: NOX_DL_WORKERS(10) NOX_RAMDIR(/dev/shm/nox) NOX_RAM_HEADROOM_GB(40) NOX_DL_FLOOR_GB(5) NOX_DL_DRY=1
R=/workspace/nox; cd "$R" || exit 0; D=$(cd "$(dirname "$0")" && pwd)
PY=$R/venv/bin/python; [ -x "$PY" ] || PY=python3
mkdir -p state logs "$R/.cache/huggingface"
export NOX_RAMDIR="${NOX_RAMDIR:-/dev/shm/nox}" NOX_DL_WORKERS="${NOX_DL_WORKERS:-10}" HF_HOME="${HF_HOME:-$R/.cache/huggingface}"
exec 9>state/download_all.lock; flock -n 9 || { echo "download_all уже запущен"; exit 0; }
# RAM-каталог: если не tmpfs — смонтировать tmpfs по доступной RAM (запас под тело ~22ГБ и советников)
if ! mkdir -p "$NOX_RAMDIR" 2>/dev/null || [ "$(stat -f -c %T "$NOX_RAMDIR" 2>/dev/null)" != "tmpfs" ]; then
  AV=$(awk '/MemAvailable/{printf "%d",$2/1048576}' /proc/meminfo); SZ=$(( AV - ${NOX_RAM_HEADROOM_GB:-40} ))
  if [ "$SZ" -gt 8 ]; then mkdir -p "$NOX_RAMDIR"; mount -t tmpfs -o size=${SZ}G tmpfs "$NOX_RAMDIR" 2>&1 | tail -1; fi
fi
echo "RAM: $(df -h "$NOX_RAMDIR" | tail -1) | диск: $(df -h /workspace | tail -1)"
"$PY" -c "import huggingface_hub" 2>/dev/null || "$PY" -m pip install -q huggingface_hub hf_transfer 2>&1 | tail -1
"$PY" -c "import hf_transfer" 2>/dev/null || "$PY" -m pip install -q hf_transfer 2>&1 | tail -1
"$PY" "$D/download_all.py"; RC=$?
[ "${NOX_DL_DRY:-0}" = 1 ] && exit $RC
if [ -f "$R/control_repo/deploy/razum/brain_boot.py" ]; then
  echo "обновляю топологию мозга..."; timeout 120 "$PY" "$R/control_repo/deploy/razum/brain_boot.py" 2>&1 | tail -5
fi
echo "манифест: $R/state/downloaded_manifest.tsv; отчёт: $R/state/download_report.json"; exit $RC
