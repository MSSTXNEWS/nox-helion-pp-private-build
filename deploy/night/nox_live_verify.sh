#!/bin/bash
# NOX LIVE VERIFY: ТОЛЬКО ЧТЕНИЕ. Снимает с работающего сервера факты для docs/NOX_REMAINING_CHECKLIST.md (раздел C) и пишет строки
# "VERIFY <PASS|FAIL|INFO|WARN> <имя>: <деталь>" в control_reports/full_enable.txt (виден на /status.html) и state/verify/live_verify.txt.
# Ничего не перезапускает/не качает/не удаляет. Единственная нагрузка: пробный /chat d2+d3 (probe council) и GET-запросы. Запуск: bash nox_live_verify.sh
R="${NOX_ROOT:-/workspace/nox}"; D="${NOX_DEPLOY_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"; O="$R/state/verify"; mkdir -p "$O" "$R/control_reports"; cd "$R" || exit 0
exec 9>"$O/lock"; command -v flock >/dev/null && { flock -n 9 || { echo "verify уже идёт"; exit 0; }; }
PY=python3; [ -x "$R/venv/bin/python" ] && PY="$R/venv/bin/python"
OUT="$O/live_verify.txt"; REP="$R/control_reports/full_enable.txt"; : > "$OUT"
V(){ local m="VERIFY $*"; echo "$m" >> "$OUT"; echo "$(date -u +%FT%TZ) $m" >> "$REP"; }
V INFO start "repo=$(git -C "$R/control_repo" rev-parse --short HEAD 2>/dev/null) $(date -u +%FT%TZ)"
# 1 мозг и роли
H=$(curl -s -m8 localhost:8790/health 2>/dev/null)
if [ -n "$H" ]; then printf '%s' "$H" | "$PY" -I -c "import sys,json;d=json.load(sys.stdin);r=(d.get('brain') or {}).get('roles') or {};a=sorted(k for k,v in r.items() if v=='ACTIVE');h=sorted(k for k,v in r.items() if v!='ACTIVE');print('roles ACTIVE=%d HOLD=%d | HOLD: %s'%(len(a),len(h),','.join(h)[:200]))" 2>/dev/null | while read -r l; do V INFO roles "$l"; done; else V FAIL brain_health "мозг :8790 не отвечает"; fi
curl -s -m5 -o /dev/null -w '%{http_code}' localhost:8104/health 2>/dev/null | grep -q '^2' && V PASS body_8104 "тело отвечает" || V WARN body_8104 "тело :8104 /health не 2xx (проверить вручную; мы его не трогаем)"
# 2 каскад: council/seniors не null
NOX_ROOT="$R" bash "$D/night/nox_night_probe.sh" council >/dev/null 2>&1
if [ -f "$O/../night/probe_council.json" ]; then "$PY" -I -c "import json,sys;d=json.load(open(sys.argv[1]));print('ok=%s fails=%s'%(d.get('ok'),d.get('fails')))" "$O/../night/probe_council.json" 2>/dev/null | while read -r l; do case "$l" in ok=True*) V PASS cascade_council "$l";; *) V FAIL cascade_council "$l";; esac; done; else V FAIL cascade_council "probe_council.json не создан"; fi
# 3 загрузка моделей
LOG="$R/logs/load_all_models.txt"
grep -E 'PROBE ' "$LOG" 2>/dev/null | tail -4 | while read -r l; do V INFO probe "$(echo "$l" | cut -c1-160)"; done
grep -qE 'PROBE hf-mirror +(OK|OK\(отвечает\))' "$LOG" 2>/dev/null && V PASS mirror_reachable "hf-mirror отвечает с сервера" || V FAIL mirror_reachable "нет строки PROBE hf-mirror OK в logs/load_all_models.txt (зеркало недостижимо или загрузчик не запускался)"
if [ -f "$R/state/load_all_models_report.json" ]; then "$PY" -I -c "import json,sys;d=json.load(open(sys.argv[1]));print('downloaded=%d present=%d failed=%d skipped=%d in_ram=%d newly_active=%s won=%s'%(len(d.get('downloaded',[])),len(d.get('present',[])),len(d.get('failed',{})),len(d.get('skipped',{})),len(d.get('in_ram',[])),d.get('newly_active'),sorted(set((d.get('won') or {}).values()))))" "$R/state/load_all_models_report.json" 2>/dev/null | while read -r l; do V INFO load_report "$l"; done
  "$PY" -I -c "import json,sys;d=json.load(open(sys.argv[1]));print(len(d.get('downloaded',[])))" "$R/state/load_all_models_report.json" 2>/dev/null | grep -qE '^[1-9]' && V PASS models_downloaded ">=1 модель скачана" || V FAIL models_downloaded "0 скачанных (см. FAIL-строки в logs/load_all_models.txt)"
else V FAIL load_report "state/load_all_models_report.json нет — загрузчик не доходил до конца"; fi
"$PY" -I - "$R/state/model_shas" <<'PYE' 2>/dev/null | while read -r l; do V INFO integrity "$l"; done
import json, glob, sys, collections
c = collections.Counter(); bad = []
for f in glob.glob(sys.argv[1] + "/*.json"):
    try: d = json.load(open(f)); c[(d.get("integrity") or "?").split(":")[0]] += 1; bad += d.get("sha_mismatch") or []
    except Exception: c["unreadable"] += 1
print("манифестов=%d %s sha_mismatch=%d" % (sum(c.values()), dict(c), len(bad)))
PYE
"$PY" -I "$D/ram_budget.py" --json 2>/dev/null | head -c 400 | while read -r l; do V INFO ram_budget "$l"; done
# 4 флаги и VRAM
"$PY" -I -c "import json,sys;d=json.load(open(sys.argv[1]));v=float(d.get('NOX_VRAM_GB') or 0);print('NOX_VRAM_GB=%s STREAM=%s PAR_ADV=%s KV_REUSE=%s'%(d.get('NOX_VRAM_GB'),d.get('NOX_STREAM'),d.get('NOX_PAR_ADV'),d.get('NOX_KV_REUSE')))" "$R/state/nox_env.json" 2>/dev/null | while read -r l; do V INFO flags "$l (VRAM>реальных ГБ режется в common._vram_budget)"; done
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader 2>/dev/null | head -1 | while read -r l; do V INFO gpu "$l"; done
[ -f "$R/state/cascade_restart.owner" ] && V INFO cascade_lock "последний рестарт каскада: $(cat "$R/state/cascade_restart.owner")"
# 5 веб
WB=$(head -1 "$R/state/web_branch" 2>/dev/null); V INFO web_branch "${WB:-web-live (по умолч.)}; redesign HEAD=$(git -C "$R/webserve_redesign" rev-parse --short HEAD 2>/dev/null) /new HEAD=$(git -C "$(ls -d "$R"/webserve/new "$R"/pub/new 2>/dev/null | head -1)" rev-parse --short HEAD 2>/dev/null)"
L=$(cat "$R/state/full_enable/latest" 2>/dev/null)
if [ -n "$L" ] && [ -d "$L" ]; then V INFO full_enable_steps "$(ls "$L/done" 2>/dev/null | tr '\n' ' ')"; for f in "$L"/web_smoke_stage.json "$L"/web_smoke_live.json; do [ -f "$f" ] && "$PY" -I -c "import json,sys;d=json.load(open(sys.argv[1]));print('%s verdict=%s'%(sys.argv[1].split('/')[-1],d.get('verdict')))" "$f" 2>/dev/null | while read -r l; do case "$l" in *PASS*) V PASS web_smoke "$l";; *) V FAIL web_smoke "$l";; esac; done; done
else V WARN full_enable_steps "full_enable ещё не запускался (нет state/full_enable/latest)"; fi
# 6 диск
V INFO disk "$(df -h "$R" | tail -1 | tr -s ' ') | shm: $(df -h /dev/shm 2>/dev/null | tail -1 | tr -s ' ')"
[ -d "$R/_to_delete" ] && V INFO quarantine "_to_delete=$(du -sh "$R/_to_delete" 2>/dev/null | cut -f1) (карантин на той же ФС НЕ освобождает место; удаление = только решение Создателя по манифесту)"
[ -f "$R/state/disk_cleanup_manifest.tsv" ] && V INFO cleanup_manifest "строк=$(($(wc -l < "$R/state/disk_cleanup_manifest.tsv")-1))"
V INFO end "готово; строки VERIFY — в control_reports/full_enable.txt (/status.html) и $OUT"
