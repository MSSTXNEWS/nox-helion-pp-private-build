#!/bin/bash
# load_all_models (v2, RAM-only, multi-source): модели -> tmpfs /dev/shm/nox (кэш загрузок /dev/shm/nox_cache). Веса на /workspace НЕ пишутся.
# Источники по порядку: hf-mirror.com (ОСНОВНОЙ) -> huggingface.co -> (опц.) NOX_EXTRA_HF_MIRRORS / direct / modelscope (NOX_USE_MODELSCOPE=1, по умолч. ВЫКЛ: DNS-блок).
# Проба достижимости хостов — первой строкой лога. Не влезло в RAM-бюджет -> SKIP "too big for RAM budget". Идемпотентно, ничего не удаляет, VRAM не трогает, обучения нет.
# Режимы: (пусто)=полный | --plan | --warm-only.  env: см. шапку load_all_models.py
R="${NOX_ROOT:-/workspace/nox}"; export NOX_ROOT="$R"; D="${NOX_DEPLOY_DIR:-$(cd "$(dirname "$0")" && pwd)}"
mkdir -p "$R/state" "$R/logs" 2>/dev/null; cd "$R" 2>/dev/null || cd /
# политика размещения: existing compute.env is data, never allowed to
# override a DL100 explicitly authorized download-only, no-GPU, no-service run.
DL100_PINNED_ONLY="${NOX_DOWNLOAD_ONLY:-0}"
DL100_PINNED_SKIP="${NOX_LOAD_SKIP:-}"
DL100_PINNED_WORKERS="${NOX_DL_WORKERS:-1}"
DL100_PINNED_FILE_WORKERS="${NOX_DL_FILE_WORKERS:-1}"
DL100_PINNED_FLOOR="${NOX_DL_FLOOR_GB:-10}"
# In the download-only safety profile, do not execute mutable compute.env
# shell content at all; the worker already provided the required resource limits.
if [ "$DL100_PINNED_ONLY" != "1" ] && [ -f "$R/state/nox_compute.env" ]; then
  . "$R/state/nox_compute.env"
fi
if [ "$DL100_PINNED_ONLY" = "1" ]; then
  export NOX_PLACEMENT=disk NOX_LOAD_SERVE=0 NOX_LOAD_WARM=0
  export NOX_LOAD_GPU_TIER=0 NOX_LOAD_HEAVY=0 NOX_LOAD_FORCE=0
  export NOX_LOAD_SKIP="$DL100_PINNED_SKIP" CUDA_VISIBLE_DEVICES=""
  export NOX_DL_WORKERS="$DL100_PINNED_WORKERS"
  export NOX_DL_FILE_WORKERS="$DL100_PINNED_FILE_WORKERS"
  export NOX_DL_FLOOR_GB="$DL100_PINNED_FLOOR"
fi
PY="$R/venv/bin/python"; [ -x "$PY" ] || PY=python3
export NOX_RAMDIR="${NOX_RAMDIR:-/dev/shm/nox}" NOX_HF_CACHE="${NOX_HF_CACHE:-/dev/shm/nox_cache}"
export HF_ENDPOINT="${NOX_MIRROR:-https://hf-mirror.com}" HF_HUB_ENDPOINT="${NOX_MIRROR:-https://hf-mirror.com}" HF_HOME="$NOX_HF_CACHE" HF_HUB_ENABLE_HF_TRANSFER=0 HF_HUB_DOWNLOAD_TIMEOUT="${HF_HUB_DOWNLOAD_TIMEOUT:-60}"
exec 9>"$R/state/download_all.lock"; flock -w 900 9 || { echo "lock занят >15 мин — выходим без ошибки"; exit 0; }
echo "[$(date '+%F %T')] tmpfs: $(df -h /dev/shm 2>/dev/null | tail -1)" >> "$R/logs/load_all_models.txt"
if [ "$1" != "--plan" ]; then
  mkdir -p "$NOX_RAMDIR" "$NOX_HF_CACHE" 2>/dev/null
  # бюджет по cgroup контейнера (ram_budget.py): min(tmpfs free, cgroup_limit-usage-headroom); headroom=max(40ГБ,25% лимита); NOX_RAM_BUDGET_GB = жёсткий верх
  BJ=$("$PY" -I "$D/ram_budget.py" --json 2>>"$R/logs/load_all_models.txt"); BG=$("$PY" -I "$D/ram_budget.py" 2>/dev/null); BG=${BG:-0}
  echo "RAM budget: ${BG}G  $BJ" | tee -a "$R/logs/load_all_models.txt"
  # tmpfs: если $NOX_RAMDIR не tmpfs — монтируем отдельный (размер = бюджет без учёта tmpfs-free), иначе используем как есть.
  if [ "${NOX_PLACEMENT:-ram}" != "disk" ] && [ "$(stat -f -c %T "$NOX_RAMDIR" 2>/dev/null)" != "tmpfs" ]; then
    SZ=$("$PY" -I "$D/ram_budget.py" --mount-size 2>/dev/null); SZ=${SZ:-0}; [ "$SZ" -gt 4 ] && mount -t tmpfs -o size=${SZ}G tmpfs "$NOX_RAMDIR" 2>&1 | tail -1
  fi
  [ "$NOX_PLACEMENT" = disk ] || [ "$BG" -ge 1 ] || { echo "RAM-бюджет ${BG}G < 1G (cgroup-запас мал) — НЕ качаем (защита тела :8104)" | tee -a "$R/logs/load_all_models.txt"; exit 0; }
  [ "$NOX_PLACEMENT" = disk ] || [ "$(stat -f -c %T "$NOX_RAMDIR" 2>/dev/null)" = "tmpfs" ] || { echo "RAMDIR $NOX_RAMDIR не tmpfs — НЕ качаем (защита диска)" | tee -a "$R/logs/load_all_models.txt"; exit 0; }
  if [ "$DL100_PINNED_ONLY" = "1" ]; then
    "$PY" -c "import huggingface_hub" 2>/dev/null ||
      { echo "NOX_DOWNLOAD_ONLY=HOLD_HF_DEPENDENCY_MISSING"; exit 75; }
  else
    "$PY" -c "import huggingface_hub" 2>/dev/null ||
      "$PY" -m pip install -q --no-cache-dir huggingface_hub 2>&1 | tail -1
  fi
fi
rc=0
"$PY" -I "$D/load_all_models.py" "$@" || rc=$?
# Only after a completed loader may its owned cache be pruned.
# Failed transfers retain resumable parts; native failure exit is propagated.
if [ "$rc" -eq 0 ] && [ "${1:-}" != "--plan" ]; then
  "$PY" -I "$D/hf_cache_prune.py" "$NOX_HF_CACHE" >> "$R/logs/load_all_models.txt" 2>&1 || true
fi
echo "лог: $R/logs/load_all_models.txt | отчёт: $R/state/load_all_models_report.json | карта: $R/state/NOX_DOWNLOAD_MAP.live.md | loader_rc=$rc"
exit "$rc"
