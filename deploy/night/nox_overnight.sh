#!/bin/bash
# NOX OVERNIGHT: безопасная ночная цепочка, запускается ФОНОМ из control/slot11.cmd (поллер не блокируется).
# Порядок: S1 каскад(рестарт+самотест) -> S2 load_all_models -> S3 selfwork night -> S4 features P0 (только STAGING).
# Идемпотентно: сентинелы state/overnight/done/<step>.{ok,fail,skip}; flock = один экземпляр; повторный запуск безвреден.
# НЕ удаляет, НЕ трогает тело (:8104), НЕ трогает llama-swap, обучение не включает, web-live не коммитит. Отчёт: control_reports/overnight.txt
R=/workspace/nox; CR=$R/control_repo; D=$CR/deploy; O=$R/state/overnight; DN=$O/done; REP=$R/control_reports/overnight.txt
mkdir -p "$DN" "$R/logs" "$R/control_reports" "$R/state/staging"; cd "$R" || exit 0
exec 9>"$O/lock"; if command -v flock >/dev/null; then flock -n 9 || { echo "overnight уже работает"; exit 0; }; fi
run(){ "$@" 9>&-; }   # дети НЕ наследуют fd flock (иначе демоны, запущенные скриптами, держали бы замок)
L(){ echo "$(date -u +%FT%TZ) $*" >> "$REP"; }
term(){ [ -f "$DN/$1.ok" ] || [ -f "$DN/$1.fail" ] || [ -f "$DN/$1.skip" ]; }
holdlog(){ local m="$1 $2"; [ "$(cat "$O/lasthold.$1" 2>/dev/null)" = "$m" ] && return; echo "$m" > "$O/lasthold.$1"; L "$1 HOLD: $2"; }
findf(){ local f; for f in "$D/$1" "$D"/*/"$1"; do [ -f "$f" ] && { echo "$f"; return; }; done; find "$CR" -maxdepth 3 -name "$1" -type f -print -quit 2>/dev/null; }
# статический скан чужого скрипта на опасное (удаления -r, kill тела, llama-swap, обучение, push). Совпало -> HOLD. Обход: touch state/overnight/approved_<step>
scan(){ [ -f "$O/approved_$2" ] && return 0; local h; h=$(grep -vE '^\s*#' "$1" | grep -nE 'rm +(-[a-zA-Z]*[rR]|--recursive)|fuser +-k +8104|(pkill|kill)[^|;]*(llama|8104)|TRAIN_OK|enable_training|supervisorctl +(restart|stop)[^|;]*(llama|swap|body)|llama-swap[^|;]*(config|restart|\.yaml)|git +push' | head -5); [ -z "$h" ] && return 0; SCANMSG="SAFETY-SCAN flagged $(basename "$1"): $(echo "$h" | tr "\n" " " | cut -c1-300)"; return 1; }
body_sig(){ pgrep -f -- '--port 8104|:8104' 2>/dev/null | sort | tr '\n' ' '; }
PY0=python3; [ -x "$R/venv/bin/python" ] && PY0="$R/venv/bin/python"
START=$(date +%s); DEADLINE=$((START+12*3600)); echo $START > "$O/started_at"
L "=== OVERNIGHT старт (pid $$, root=$R, repo HEAD=$(git -C "$CR" rev-parse --short HEAD 2>/dev/null)) ==="

s1(){
  local a; a=$(cat "$DN/s1.attempts" 2>/dev/null || echo 0)
  [ "$a" -ge 2 ] && { L "S1 попытки исчерпаны -> fail (идём дальше)"; touch "$DN/s1.fail"; return; }
  [ -f "$D/fix_cascade_reliable.sh" ] && [ -f "$D/serve_web_8080.sh" ] || { holdlog S1 "нет fix_cascade_reliable.sh/serve_web_8080.sh в репо"; return; }
  echo $((a+1)) > "$DN/s1.attempts"; L "S1 каскад: рестарт мозга :8790 (fix_cascade_reliable.sh) + веб-адаптер :8080 (serve_web_8080.sh), попытка $((a+1))"
  local B0 B1; B0=$(body_sig)
  # стрим пока ВЫКЛ (включение вживую = одобрение A3); бюджеты как у всех лаунчеров
  NOX_GPU_TOTAL_GB="${NOX_GPU_TOTAL_GB:-$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | head -1 | awk '{ if ($1>0) printf "%d",$1/1024 }')}"; : "${NOX_GPU_TOTAL_GB:=48}"   # реальный VRAM GPU (раньше было жёстко 200 при ~14.6 ГБ свободных)
  NOX_STREAM="${NOX_STREAM:-$("$PY0" -I -c "import json;print(json.load(open('$R/state/nox_env.json')).get('NOX_STREAM',0))" 2>/dev/null || echo 0)}"; export NOX_CASCADE_CALLER=overnight_S1 NOX_STREAM NOX_VRAM_GB="${NOX_VRAM_GB:-${NOX_GPU_TOTAL_GB:-48}}" NOX_ADVISOR_DEADLINE="${NOX_ADVISOR_DEADLINE:-220}" NOX_BODY_URL="${NOX_BODY_URL:-http://127.0.0.1:8104}"
  run timeout 1500 bash "$D/fix_cascade_reliable.sh" > logs/overnight_s1_cascade.log 2>&1; L "S1 fix_cascade_reliable rc=$?"
  run timeout 240 bash "$D/serve_web_8080.sh" > logs/overnight_s1_web.log 2>&1; L "S1 serve_web_8080 rc=$?"
  local i okb=0 okw=0; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
    curl -s -m5 localhost:8790/health 2>/dev/null | grep -q '"ok"' && okb=1; curl -s -o /dev/null -m5 localhost:8080/ 2>/dev/null && okw=1
    [ $okb = 1 ] && [ $okw = 1 ] && break; sleep 5; done
  L "S1 health: мозг:8790=$okb веб:8080=$okw"
  B1=$(body_sig); [ "$B0" = "$B1" ] && L "S1 тело :8104 не тронуто (pids: $B1)" || L "S1 ВНИМАНИЕ: набор pid тела изменился ($B0 -> $B1) — проверить"
  L "S1 самотест (из logs/fix_cascade_reliable.txt):"; grep -E 'depth=|path|совет|старшие|ответили|СОВЕТ|СТАРШИЕ|ГОТОВО|ДИАГНОЗ' logs/fix_cascade_reliable.txt 2>/dev/null | tail -16 | sed 's/^/    /' >> "$REP"
  L "S1 самотест простой (depth=0, один быстрый путь):"
  curl -s -m120 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"привет, ответь одним словом","source":"owner","depth":0}' 2>/dev/null | python3 -I -c "import sys,json;d=json.load(sys.stdin);a=d.get('advisors') or {};print('    path:',d.get('path'),'| СОВЕТ:',a.get('council'),'| СТАРШИЕ:',a.get('seniors'),'| final:',(d.get('final') or '')[:60])" >> "$REP" 2>/dev/null || echo "    (нет JSON-ответа от мозга)" >> "$REP"
  [ $okb = 1 ] && { touch "$DN/s1.ok"; L "S1 OK"; } || L "S1 мозг не ответил — повтор (макс 2 попытки)"
}
s2(){
  local f; f=$(findf load_all_models.sh); [ -z "$f" ] && { holdlog S2 "waiting for load_all_models.sh (перепроверка каждые 60с)"; return; }
  scan "$f" s2 || { holdlog S2 "$SCANMSG; ждёт ревью (или touch state/overnight/approved_s2)"; return; }
  L "S2 load_all_models: $f (CPU/RAM only: CUDA_VISIBLE_DEVICES пуст, таймаут 2ч)"
  CUDA_VISIBLE_DEVICES="" NOX_ROOT=$R NOX_VRAM_SAFE=1 run timeout 7200 bash "$f" > logs/overnight_s2_load_models.log 2>&1; local rc=$?
  L "S2 rc=$rc; хвост лога:"; tail -12 logs/overnight_s2_load_models.log | sed 's/^/    /' >> "$REP"
  [ $rc = 0 ] && touch "$DN/s2.ok" || touch "$DN/s2.fail"
}
s3(){
  [ -f "$D/selfwork_load_night.sh" ] || { holdlog S3 "нет selfwork_load_night.sh"; return; }
  L "S3 selfwork night: сид очереди (staging) + служба nox_selfwork"
  run timeout 600 bash "$D/selfwork_load_night.sh" > logs/overnight_s3_selfwork.log 2>&1; local rc=$?
  tail -8 logs/overnight_s3_selfwork.log | sed 's/^/    /' >> "$REP"
  command -v supervisorctl >/dev/null && L "S3 nox_selfwork: $(supervisorctl status nox_selfwork 2>&1 | head -1)"
  [ $rc = 0 ] && touch "$DN/s3.ok" || touch "$DN/s3.fail"; L "S3 rc=$rc"
}
staging_contract_ok(){ # $1=script $2=staging root: поведенческая проверка — скрипт сам подтверждает режим staging и что корень записи = $2 (не поиск слова)
  local f="$1" sr="$2" o srr; grep -q -- '--check' "$f" || return 1   # старый скрипт без --check не запускаем вслепую (--check у него бы выполнил всё)
  mkdir -p "$sr"; srr=$(realpath -m "$sr"); o=$(NOX_ROOT="$R" NOX_STAGING=1 NOX_APPLY=0 NOX_APPLIED=false NOX_STAGING_ROOT="$sr" NOX_STAGE_ROOT="$sr" timeout 30 bash "$f" --check 2>&1)
  printf '%s\n' "$o" | grep -qx 'CHECK_OK' && printf '%s\n' "$o" | grep -qx 'MODE=staging' && printf '%s\n' "$o" | grep -qx "WRITE_ROOT=$srr"
}
s4(){
  local f; f=$(findf integrate_features_P0.sh); [ -z "$f" ] && { holdlog S4 "waiting for integrate_features_P0.sh (перепроверка каждые 60с)"; return; }
  scan "$f" s4 || { holdlog S4 "$SCANMSG; ждёт ревью (или touch state/overnight/approved_s4)"; return; }
  local SR=$R/state/staging/features_P0 W0 W1; mkdir -p "$SR"
  staging_contract_ok "$f" "$SR" || { holdlog S4 "скрипт не подтвердил staging-контракт (--check: MODE=staging, WRITE_ROOT=$SR) — не запускаю вслепую"; return; }
  W0=$(git -C "$R/webserve" rev-parse HEAD 2>/dev/null); L "S4 integrate_features_P0 в STAGING root=$SR (applied=false), web-live HEAD до=$W0"
  NOX_STAGING=1 NOX_APPLY=0 NOX_APPLIED=false NOX_STAGING_ROOT="$SR" NOX_STAGE_ROOT="$SR" NOX_ROOT=$R run timeout 1800 bash "$f" > logs/overnight_s4_features_P0.log 2>&1; local rc=$?
  W1=$(git -C "$R/webserve" rev-parse HEAD 2>/dev/null); [ "$W0" = "$W1" ] && L "S4 web-live не изменён" || L "S4 ВНИМАНИЕ: web-live HEAD изменился $W0 -> $W1"
  tail -12 logs/overnight_s4_features_P0.log | sed 's/^/    /' >> "$REP"; L "S4 rc=$rc"
  [ $rc = 0 ] && touch "$DN/s4.ok" || touch "$DN/s4.fail"
}
while [ "$(date +%s)" -lt "$DEADLINE" ]; do
  term s1 || s1
  if term s1; then
    term s2 || s2
    if term s2 || [ $(( $(date +%s) - START )) -ge 1800 ]; then term s3 || s3; fi   # без load_all_models селфворк стартует после 30-мин. ожидания
    term s3 && { term s4 || s4; }
  fi
  term s1 && term s2 && term s3 && term s4 && break
  sleep 60
done
L "=== OVERNIGHT конец: s1=$(ls $DN | grep '^s1\.[a-z]*$' | tr '\n' ' ') s2=$(ls $DN | grep '^s2\.[a-z]*$' | tr '\n' ' ') s3=$(ls $DN | grep '^s3\.[a-z]*$' | tr '\n' ' ') s4=$(ls $DN | grep '^s4\.[a-z]*$' | tr '\n' ' ') ==="
