#!/bin/bash
# load_all_models: ВСЕ не загруженные модели -> диск (изолированно, sha, манифест) + RAM (tmpfs), CPU-службы ролей, перерегистрация ролей, самопроверка.
# VRAM не трогает. Идемпотентно. Ничего не удаляет. Не падает целиком (провал модели = skip+log). Лог: $NOX_ROOT/logs/load_all_models.txt
# Режимы: (пусто)=полный | --plan | --warm-only.  env: см. шапку load_all_models.py
R="${NOX_ROOT:-/workspace/nox}"; export NOX_ROOT="$R"; D=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$R/state" "$R/logs" "$R/.cache/huggingface" 2>/dev/null; cd "$R" 2>/dev/null || cd /
PY="$R/venv/bin/python"; [ -x "$PY" ] || PY=python3
export NOX_RAMDIR="${NOX_RAMDIR:-/dev/shm/nox}" HF_HOME="${HF_HOME:-$R/.cache/huggingface}"
exec 9>"$R/state/download_all.lock"; flock -w 900 9 || { echo "lock занят >15 мин (download_all) — выходим без ошибки"; exit 0; }
if [ "$1" != "--plan" ]; then
  mkdir -p "$NOX_RAMDIR" 2>/dev/null
  if [ "$(stat -f -c %T "$NOX_RAMDIR" 2>/dev/null)" != "tmpfs" ] || [ "$(df -BG --output=size "$NOX_RAMDIR" 2>/dev/null | tail -1 | tr -dc 0-9)" -lt 16 ] 2>/dev/null; then
    AV=$(awk '/MemAvailable/{printf "%d",$2/1048576}' /proc/meminfo); SZ=$(( AV - ${NOX_RAM_HEADROOM_GB:-40} ))
    [ "$SZ" -gt 8 ] && mount -t tmpfs -o size=${SZ}G tmpfs "$NOX_RAMDIR" 2>&1 | tail -1
  fi
  "$PY" -c "import huggingface_hub" 2>/dev/null || "$PY" -m pip install -q huggingface_hub hf_transfer 2>&1 | tail -1
  "$PY" -c "import hf_transfer" 2>/dev/null || "$PY" -m pip install -q hf_transfer 2>&1 | tail -1
fi
"$PY" -I "$D/load_all_models.py" "$@"; RC=$?
echo "лог: $R/logs/load_all_models.txt | отчёт: $R/state/load_all_models_report.json | живая карта: $R/state/NOX_DOWNLOAD_MAP.live.md"
exit 0
