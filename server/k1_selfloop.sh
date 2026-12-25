#!/bin/bash
# Ядро самодописания: ставит в patches/ и staging/, назначает модели из уже запущенных (ничего не качает), запускает цикл под nice 19.
# Службы и боевые файлы не трогает. STOP не снимает.
ROOT=${NOX_ROOT:-/workspace/nox}; cd "$ROOT" || exit 1
REPO=${NOX_REPO:-$ROOT/state/lanes_repo}; REF=${NOX_REF:-refs/remotes/cl/apk}
S="$ROOT/patches/selfloop2_src"; mkdir -p "$S" || exit 1
git -C "$REPO" archive "$REF" server/selfloop2 | tar -x -C "$S" --strip-components=2 || { echo "НЕ СКАЧАНО"; exit 1; }
P(){ echo "http://127.0.0.1:$1/v1"; }
export SELFLOOP_API="$(P 6020)"                                  # пишет: Qwen3-30B на карте, 8 потоков
export SELFLOOP_REVIEW_APIS="$(P 5930),$(P 8122),$(P 8190)"       # проверяет другая модель
export SELFLOOP_ACCEL_ENDPOINTS="$(P 6020),$(P 5930),$(P 8104),$(P 8122),$(P 8190),$(P 5808)"  # рой
export SELFLOOP_ACCEL_HEAVY_PORT=6020 SELFLOOP_WORKERS=8 SELFLOOP_ACCEL_MAX_WORKERS=8 SELFLOOP_MAX_TASKS=16 SELFLOOP_MAX_CALLS_PER_HOUR=2000 SELFLOOP_INTERVAL=60
O=/tmp/nox_selfloop_report.txt
{ echo "== модели"; for p in 6020 5930 8104 8122 8190 5808; do echo "$p: $(curl -s -m 4 http://127.0.0.1:$p/v1/models | grep -oE '"id": ?"[^"]*"' | head -1)"; done
  echo "== изоляция и сканеры"; for t in bwrap unshare setpriv git semgrep gitleaks; do echo "$t: $(command -v $t || echo нет)"; done
  for s in STOP channel/STOP state/STOP state/bus/OFF /run/nox/STOP; do [ -e "$s" ] && echo "СТОП-файл лежит: $s"; done
  echo "== установка"; bash "$S/install_selfloop.sh"; echo "код $?"
  sleep "${NOX_WAIT:-90}"
  echo "== статус"; cat state/bus/status/selfloop2.json 2>/dev/null
  echo; echo "== журнал цикла"; for f in staging/selfloop/*.log staging/selfloop/logs/*.log patches/selfloop2/logs/loop*.log; do [ -f "$f" ] && { echo "-- $f"; tail -15 "$f"; }; done
  echo "== готовые изменения в staging"; find staging -maxdepth 3 -name .git -type d 2>/dev/null | while read g; do git -C "${g%/.git}" log --oneline -10 2>/dev/null; done
} 2>&1 | tee $O | cut -c1-200
CFG=secrets/drive_media_gdrive.conf; REM=$(rclone --config $CFG listremotes 2>/dev/null | head -1)
rclone --config $CFG --drive-root-folder-id 1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH copyto $O "${REM}TO_OM-AI-004 — OM-AI-001 — самодописание $(date +%H%M).txt" 2>/dev/null && echo "отправлено на Диск" || echo "на Диск НЕ отправлено"
echo "== КОНЕЦ"
