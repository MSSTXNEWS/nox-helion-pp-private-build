#!/bin/bash
# NOX FULL ENABLE — ОДНА идемпотентная точка входа «всё включить и перезапустить» (вау-чат + вау-веб). Перезапускаемая: повторный запуск безвреден.
# Запуск: вручную `bash deploy/nox_full_enable.sh [--dry]` или через control/slot13.cmd (сейчас ПРИПАРКОВАН как control/approved/A6_full_enable.cmd — включает Создатель)
# Отчёт: $NOX_ROOT/control_reports/full_enable.txt (копируется на GitHub slot10). Сентинелы: $NOX_ROOT/state/full_enable/run_<ts>/done/<шаг>.{ok,fail,skip,held}
#
# ПОРЯДОК: s0 preflight -> s1 env-флаги -> s2 каскад (fix_cascade_reliable.sh) + веб-адаптер (serve_web_8080.sh) + ждём /health :8790 и :8080
#   -> s3 ВЕБ-РЕДИЗАЙН: staging-порт -> смок-тест настоящим ходом -> переключение живого веба ТОЛЬКО при PASS (иначе откат/без изменений)
#   -> s4 load_all_models.sh (ФОНОМ: диск+RAM, CPU, без VRAM) -> s5 selfwork_load_night.sh -> s6 integrate_features_P0.sh (STAGING)
#   -> s7 самопроверка иллюстраций -> s8 критик CompassVerifier (opt-in) -> s9 ожидание s4 + итог.
#
# ФЛАГИ (env; значения по умолчанию = «вау включён»; =0 выключает):
#   NOX_ENABLE_STREAMING=1  потоковые ответы (NOX_STREAM=1 в мозге и веб-адаптере). 0 -> NOX_STREAM=0.
#   NOX_PAR_ADV=1           параллельные советники: тело+разложение одновременно, локальный совет и старшие (только d3) одним веером. Реализовано в smart_chat.py.
#   NOX_ACCEL=1             прочие ускорения: NOX_PARALLEL=1, NOX_KV_REUSE=1 (cache_prompt: повторное использование KV общего префикса), NOX_SATURATE_STOP=1
#                           (раннее закрытие при насыщении), ограниченные дедлайны (NOX_COUNCIL_DEADLINE=40, NOX_SENIOR_DEADLINE=12, NOX_DECOMP_DEADLINE=30, NOX_SVOD_GRACE=15).
#   NOX_ILLUSTRATE=1        диаграммы mermaid + фото Wikipedia в ответах (illustrate.py).
#   NOX_ENABLE_REDESIGN=1   пробовать веб web-live-redesign (коммит NOX_REDESIGN_SHA, по умолч. round-3 6387bd76...; иной tip = HOLD): staging -> смок -> переключение при PASS. 0 -> веб не трогаем.
#   NOX_LOAD_HEAVY=0        ТИР СОЗДАТЕЛЯ: тяжёлые модели 7-8B fp16/FLUX (только на диск). НЕ включать без слова Создателя. По умолч. 0.
#   NOX_ENABLE_CRITIC=0     запустить CompassVerifier-критик (CPU, ~13 ГБ ОЗУ) и прописать NOX_CRITIC_URL. По умолч. 0 (opt-in).
#   NOX_SKIP_LOAD=0 / NOX_SKIP_FEATURES=0 / NOX_SKIP_SELFWORK=0   пропуск шагов (1).
# ЖЁСТКИЙ КАНОН: ничего не удаляется (откат веба = перезапись state/web_branch, не rm); обучение не включается (TRAIN_OK/enable_training не трогаем);
# тело :8104 не убиваем (pid-снимки до/после); скачанное — недоверенное (изолированные каталоги, sha, манифест — делает load_all_models);
# features — только STAGING (applied=false); живой веб меняется ТОЛЬКО переключением редизайна после смок-теста, с откатом.
DRY=0; [ "$1" = "--dry" ] && DRY=1
R="${NOX_ROOT:-/workspace/nox}"; export NOX_ROOT="$R"
D="${NOX_DEPLOY_DIR:-$R/control_repo/deploy}"; [ -f "$D/fix_cascade_reliable.sh" ] || D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${NOX_ENABLE_STREAMING:=1}" "${NOX_PAR_ADV:=1}" "${NOX_ACCEL:=1}" "${NOX_ILLUSTRATE:=1}" "${NOX_ENABLE_REDESIGN:=1}" "${NOX_LOAD_HEAVY:=0}" "${NOX_ENABLE_CRITIC:=0}"
: "${NOX_SKIP_LOAD:=0}" "${NOX_SKIP_FEATURES:=0}" "${NOX_SKIP_SELFWORK:=0}" "${NOX_REDESIGN_SHA:=6387bd76341587adda9ca0323bb475bf64403c2a}" "${NOX_STAGE_PORT:=8081}"
REPO="https://github.com/MSSTXNEWS/nox-helion-pp-private-build"
O="$R/state/full_enable"; TS=$(date +%Y%m%d_%H%M%S); RUN="$O/run_$TS"; DN="$RUN/done"; REP="$R/control_reports/full_enable.txt"
mkdir -p "$DN" "$R/logs" "$R/control_reports" "$R/state/staging"; cd "$R" || exit 0
echo "$RUN" > "$O/latest"
exec 9>"$O/lock"; if command -v flock >/dev/null; then flock -n 9 || { echo "full_enable уже работает (lock $O/lock)"; exit 0; }; fi
run(){ "$@" 9>&-; }      # дети НЕ наследуют fd flock (демоны не держат замок)
L(){ local m; m="$(date -u +%FT%TZ) $*"; echo "$m" >> "$REP"; echo "$m"; }
mark(){ touch "$DN/$1.$2"; L "[$1] -> $2 ${3:-}"; }
body_sig(){ pgrep -f -- '--port 8104|:8104' 2>/dev/null | sort | tr '\n' ' '; }
http_ok(){ curl -s -o /dev/null -m5 -w '%{http_code}' "$1" 2>/dev/null | grep -q '^2'; }
wait_url(){ local u="$1" t="${2:-120}" i; for i in $(seq 1 $((t/5))); do http_ok "$u" && return 0; sleep 5; done; return 1; }
brain_ok(){ curl -s -m5 localhost:8790/health 2>/dev/null | grep -q '"ok"'; }
brain_chat_ok(){ curl -s -m150 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"Ответь одним словом: проверка","source":"owner","depth":0}' 2>/dev/null | "$PY" -I -c "import sys,json;sys.exit(0 if json.load(sys.stdin).get('final') else 1)" 2>/dev/null; }
wait_brain(){ local t="${1:-150}" i; for i in $(seq 1 $((t/5))); do brain_ok && return 0; sleep 5; done; return 1; }
PY=python3; [ -x "$R/venv/bin/python" ] && PY="$R/venv/bin/python"
START=$(date +%s); DEADLINE=$((START+6*3600)); B0=$(body_sig)
L "=== FULL ENABLE старт run=$TS dry=$DRY repo=$(git -C "$R/control_repo" rev-parse --short HEAD 2>/dev/null) D=$D ==="
L "флаги: STREAM=$NOX_ENABLE_STREAMING PAR_ADV=$NOX_PAR_ADV ACCEL=$NOX_ACCEL ILLUSTRATE=$NOX_ILLUSTRATE REDESIGN=$NOX_ENABLE_REDESIGN($NOX_REDESIGN_SHA) LOAD_HEAVY=$NOX_LOAD_HEAVY CRITIC=$NOX_ENABLE_CRITIC"
[ "$DRY" = 1 ] && { L "DRY: ничего не запускаю"; exit 0; }

# ---------- s0 preflight ----------
s0(){
  L "s0 preflight: диск $(df -BG --output=avail "$R" 2>/dev/null | tail -1 | tr -d ' ') свободно; ОЗУ avail $(awk '/MemAvailable/{printf "%d ГБ",$2/1048576}' /proc/meminfo); тело :8104 pids=[$B0]"
  [ -z "$B0" ] && L "s0 ВНИМАНИЕ: процесс тела :8104 не найден (мы его не запускаем и не трогаем) — каскад может ответить HOLD:body-down"
  local W; W="$(cat state/web_branch 2>/dev/null | head -1)"; L "s0 текущая ветка живого веба: ${W:-web-live (по умолч.)}; webserve HEAD=$(git -C webserve rev-parse --short HEAD 2>/dev/null) redesign HEAD=$(git -C webserve_redesign rev-parse --short HEAD 2>/dev/null)"
  cp -p state/nox_env.json "state/nox_env.json.bak.$TS" 2>/dev/null
  cp -p state/web_branch "state/web_branch.bak.$TS" 2>/dev/null
  cat > "$RUN/ROLLBACK.txt" <<RB
ОТКАТ ВЕБА (если редизайн нужно вернуть вручную; ничего не удаляется):
  cd $R && echo web-live > state/web_branch && NOX_ROOT=$R bash $D/serve_web_8080.sh
ОТКАТ ФЛАГОВ: восстановить state/nox_env.json.bak.$TS (cp), затем перезапуск мозга: bash $D/fix_cascade_reliable.sh
ОТКЛЮЧИТЬ ПОТОК/ПАРАЛЛЕЛЬ: NOX_ENABLE_STREAMING=0 NOX_PAR_ADV=0 bash $D/nox_full_enable.sh
RB
  mark s0 ok
}

# ---------- s1 env-флаги ----------
b01(){ [ "$1" = 1 ] && echo 1 || echo 0; }
s1(){
  NOX_GPU_TOTAL_GB="${NOX_GPU_TOTAL_GB:-$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | head -1 | awk '{ if ($1>0) printf "%d",$1/1024 }')}"; : "${NOX_GPU_TOTAL_GB:=48}"   # реальный VRAM GPU (раньше было жёстко 200 при ~14.6 ГБ свободных)
  export NOX_STREAM=$(b01 "$NOX_ENABLE_STREAMING") NOX_PAR_ADV=$(b01 "$NOX_PAR_ADV") NOX_ILLUSTRATE=$(b01 "$NOX_ILLUSTRATE") NOX_VRAM_GB="${NOX_VRAM_GB:-${NOX_GPU_TOTAL_GB:-48}}" NOX_BODY_URL="${NOX_BODY_URL:-http://127.0.0.1:8104}"
  if [ "$NOX_ACCEL" = 1 ]; then export NOX_PARALLEL=1 NOX_KV_REUSE=1 NOX_SATURATE_STOP=1 NOX_COUNCIL_DEADLINE="${NOX_COUNCIL_DEADLINE:-40}" NOX_SENIOR_DEADLINE="${NOX_SENIOR_DEADLINE:-12}" NOX_DECOMP_DEADLINE="${NOX_DECOMP_DEADLINE:-30}" NOX_SVOD_GRACE="${NOX_SVOD_GRACE:-15}" NOX_ADVISOR_DEADLINE="${NOX_ADVISOR_DEADLINE:-120}"; fi
  "$PY" -I - <<'PYE'
import json, os
p = os.environ["NOX_ROOT"] + "/state/nox_env.json"
try: d = json.load(open(p, encoding="utf-8")) or {}
except Exception: d = {}
for k in ("NOX_STREAM", "NOX_PAR_ADV", "NOX_ILLUSTRATE", "NOX_PARALLEL", "NOX_KV_REUSE", "NOX_SATURATE_STOP", "NOX_COUNCIL_DEADLINE", "NOX_SENIOR_DEADLINE", "NOX_DECOMP_DEADLINE", "NOX_SVOD_GRACE", "NOX_ADVISOR_DEADLINE"):
    if os.environ.get(k) is not None: d[k] = os.environ[k]
json.dump(d, open(p + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(p + ".tmp", p)
print("nox_env.json:", {k: d.get(k) for k in ("NOX_STREAM", "NOX_PAR_ADV", "NOX_PARALLEL", "NOX_KV_REUSE", "NOX_ILLUSTRATE", "NOX_SATURATE_STOP")})
PYE
  L "s1 флаги записаны (персист state/nox_env.json) и экспортированы для рестарта: STREAM=$NOX_STREAM PAR_ADV=$NOX_PAR_ADV ILLUSTRATE=$NOX_ILLUSTRATE KV_REUSE=${NOX_KV_REUSE:-0}"
  mark s1 ok
}

# ---------- s2 каскад + веб-адаптер ----------
ov_busy_s1(){   # ночная цепочка slot11 ещё в своём S1 (рестарт каскада)? -> не толкаемся
  local l="$R/state/overnight/lock" d="$R/state/overnight/done"; [ -e "$l" ] || return 1
  ls "$d"/s1.ok "$d"/s1.fail >/dev/null 2>&1 && return 1
  ( flock -n 8 ) 8<"$l" 2>/dev/null && return 1; return 0
}
s2(){
  local i=0; while ov_busy_s1 && [ $i -lt 50 ]; do [ $i = 0 ] && L "s2 ждём, пока ночная цепочка завершит свой S1 (до 25 мин)"; sleep 30; i=$((i+1)); done
  [ -f "$D/fix_cascade_reliable.sh" ] && [ -f "$D/serve_web_8080.sh" ] || { mark s2 fail "нет fix_cascade_reliable.sh/serve_web_8080.sh в $D"; return; }
  L "s2 каскад: fix_cascade_reliable.sh (decomp всегда; локальный совет через :8793 с d>=2; старшие только d3; тело/флаги не трогаем)"
  NOX_CASCADE_CALLER=full_enable_s2 run timeout 1700 bash "$D/fix_cascade_reliable.sh" > logs/full_enable_s2_cascade.log 2>&1; L "s2 fix_cascade_reliable rc=$? (общий замок state/cascade_restart.lock; owner=$(cat state/cascade_restart.owner 2>/dev/null))"
  L "s2 веб-адаптер: serve_web_8080.sh (ветка из state/web_branch, по умолч. web-live)"
  run timeout 300 bash "$D/serve_web_8080.sh" > logs/full_enable_s2_web.log 2>&1; L "s2 serve_web_8080 rc=$?"
  local okb=0 okw=0; wait_brain 150 && okb=1; wait_url http://127.0.0.1:8080/ 90 && okw=1
  L "s2 /health: мозг :8790=$okb веб :8080=$okw"
  grep -E 'depth=|path|совет|старшие|ответили|СОВЕТ|СТАРШИЕ|ГОТОВО|ДИАГНОЗ' logs/fix_cascade_reliable.txt 2>/dev/null | tail -14 | sed 's/^/    /' >> "$REP"
  local B1; B1=$(body_sig); [ "$B0" = "$B1" ] && L "s2 тело :8104 не тронуто (pids: $B1)" || L "s2 ВНИМАНИЕ: набор pid тела изменился ($B0 -> $B1) — проверить"
  [ $okb = 1 ] && mark s2 ok || mark s2 fail "мозг не ответил на /health"
  [ $okw = 1 ] || L "s2 веб :8080 не ответил — редизайн-шаг будет пропущен"
}

# ---------- s3 веб-редизайн: staging -> смок -> переключение ----------
web_roll_back(){   # вернуть ветку web-live (перезапись файла, не удаление) и поднять старый веб
  L "s3 ОТКАТ веба -> web-live"; echo web-live > state/web_branch
  NOX_WEB_PORT=8080 NOX_WEB_BRANCH=web-live run timeout 300 bash "$D/serve_web_8080.sh" > logs/full_enable_s3_rollback.log 2>&1
  wait_url http://127.0.0.1:8080/ 60 && L "s3 откат выполнен: :8080 отвечает (web-live)" || L "s3 ОТКАТ: :8080 НЕ отвечает — запустить вручную: bash $D/serve_web_8080.sh"
}
# смок-флаги: браузерная проверка ОБЯЗАТЕЛЬНА (нет playwright/браузера = FAIL, переключения нет); --require-stream, если потоковый вывод включён
SMOKE_FLAGS="--require-browser"; [ "${NOX_SMOKE_REQUIRE_STREAM:-0}" = 1 ] && SMOKE_FLAGS="$SMOKE_FLAGS --require-stream"   # (раньше читалась несуществующая NOX_STREAMING -> флаг не применялся никогда; теперь явный opt-in, по умолч. только warn в отчёте смока)
s3(){
  [ "$NOX_ENABLE_REDESIGN" = 1 ] || { mark s3 skip "NOX_ENABLE_REDESIGN=0"; return; }
  brain_ok || { mark s3 held "мозг :8790 не отвечает — смок-тест невозможен, живой веб не трогаем"; return; }
  http_ok http://127.0.0.1:8080/ || { mark s3 held "живой :8080 не отвечает — нечего переключать/сравнивать"; return; }
  [ -f "$D/web_smoke.py" ] || { mark s3 held "нет web_smoke.py"; return; }
  "$PY" -I -c 'from playwright.sync_api import sync_playwright' >/dev/null 2>&1 || { mark s3 held "playwright не установлен в $PY — браузерный смок ОБЯЗАТЕЛЕН (без него веб не переключаем). Активация установки: git mv control/approved/A9_install_playwright.cmd control/slot26.cmd"; return; }
  local cur; cur="$(head -1 state/web_branch 2>/dev/null | tr -dc 'A-Za-z0-9._/-')"
  if [ "$cur" = "web-live-redesign" ]; then   # уже переключено раньше: проверяем живой, при провале — откат
    L "s3 редизайн уже живой (state/web_branch) — проверяю смок-тестом живой :8080"
    run timeout 1500 "$PY" -I "$D/web_smoke.py" --base http://127.0.0.1:8080 $SMOKE_FLAGS --out "$RUN/web_smoke_live.json" >> "$REP" 2>&1; local rc=$?
    [ $rc = 0 ] && { mark s3 ok "редизайн живой, смок PASS"; return; }
    brain_chat_ok || { mark s3 held "смок не прошёл, но мозг сам не отвечает на /chat (brain_down) — откат веба бессмыслен, редизайн оставлен как есть"; return; }
    web_roll_back; mark s3 fail "живой редизайн не прошёл смок при исправном мозге -> откат на web-live"; return
  fi
  [ "${#NOX_REDESIGN_SHA}" -ge 7 ] && [[ "$NOX_REDESIGN_SHA" =~ ^[0-9a-f]+$ ]] || { mark s3 held "NOX_REDESIGN_SHA='$NOX_REDESIGN_SHA' не hex >=7 символов — пин недействителен, веб не трогаем"; return; }
  local tip; tip=$(git ls-remote --heads "$REPO" web-live-redesign 2>/dev/null | cut -c1-40)
  [ -n "$tip" ] || { mark s3 held "ветки web-live-redesign нет в репо"; return; }
  [ "${tip:0:${#NOX_REDESIGN_SHA}}" = "$NOX_REDESIGN_SHA" ] || { mark s3 held "tip web-live-redesign=$tip не равен утверждённому $NOX_REDESIGN_SHA (неутверждённый код не выкатываем; задайте NOX_REDESIGN_SHA=...)"; return; }
  local SP="$NOX_STAGE_PORT"; ss -ltn 2>/dev/null | grep -q ":$SP " && { L "s3 порт $SP занят — ищу свободный 8082-8089"; for SP in 8082 8083 8084 8085 8086 8087 8088 8089; do ss -ltn 2>/dev/null | grep -q ":$SP " || break; done; }
  L "s3 STAGING редизайна ($NOX_REDESIGN_SHA) на :$SP (папка webserve_redesign; живой :8080 не тронут)"
  NOX_WEB_PORT=$SP NOX_WEB_BRANCH=web-live-redesign NOX_WEB_DIR=webserve_redesign run timeout 300 bash "$D/serve_web_8080.sh" > logs/full_enable_s3_stage.log 2>&1
  local sh; sh=$(git -C webserve_redesign rev-parse HEAD 2>/dev/null | cut -c1-${#NOX_REDESIGN_SHA})
  if [ "$sh" != "$NOX_REDESIGN_SHA" ]; then pkill -f "nox_web${SP}.py" 2>/dev/null; mark s3 held "staging HEAD=$sh != $NOX_REDESIGN_SHA"; return; fi
  wait_url "http://127.0.0.1:$SP/" 60 || { pkill -f "nox_web${SP}.py" 2>/dev/null; mark s3 held "staging :$SP не поднялся"; return; }
  L "s3 СМОК-ТЕСТ: реальный ход /api/turn через staging-адаптер -> настоящий мозг :8790 (+ сравнение с живым :8080)"
  run timeout 1500 "$PY" -I "$D/web_smoke.py" --base "http://127.0.0.1:$SP" --baseline http://127.0.0.1:8080 --mode think --timeout 150 $SMOKE_FLAGS --out "$RUN/web_smoke_stage.json" > "$RUN/web_smoke_stage.txt" 2>&1; local rc=$?
  "$PY" -I -c "import json,sys;d=json.load(open(sys.argv[1]));print('    verdict',d['verdict']);[print('    ',k,v) for k,v in d['checks'].items()];[print('     warn:',w) for w in d['warn']]" "$RUN/web_smoke_stage.json" 2>/dev/null | cut -c1-300 >> "$REP"
  if [ $rc != 0 ]; then pkill -f "nox_web${SP}.py" 2>/dev/null; mark s3 held "смок-тест FAIL (rc=$rc) — живой веб НЕ тронут; отчёт $RUN/web_smoke_stage.json"; return; fi
  L "s3 смок PASS -> переключаю живой веб на web-live-redesign (state/web_branch; предыдущее значение сохранено в state/web_branch.bak.$TS)"
  echo web-live-redesign > state/web_branch
  NOX_WEB_PORT=8080 run timeout 300 bash "$D/serve_web_8080.sh" > logs/full_enable_s3_flip.log 2>&1
  pkill -f "nox_web${SP}.py" 2>/dev/null   # только наш staging-процесс
  if wait_url http://127.0.0.1:8080/ 60 && run timeout 1500 "$PY" -I "$D/web_smoke.py" --base http://127.0.0.1:8080 --mode think --timeout 150 $SMOKE_FLAGS --out "$RUN/web_smoke_live.json" >> "$REP" 2>&1; then
    mark s3 ok "ЖИВОЙ ВЕБ = web-live-redesign ($NOX_REDESIGN_SHA); откат: $RUN/ROLLBACK.txt"
  else web_roll_back; mark s3 fail "после переключения живой смок не прошёл -> откат на web-live"; fi
}

# ---------- s4 load_all_models (фоном) ----------
s4(){
  [ "$NOX_SKIP_LOAD" = 1 ] && { mark s4 skip "NOX_SKIP_LOAD=1"; return; }
  [ -f "$D/load_all_models.sh" ] || { mark s4 held "нет load_all_models.sh"; return; }
  L "s4 load_all_models.sh ФОНОМ (CPU/RAM only, CUDA_VISIBLE_DEVICES пуст; LOAD_HEAVY=$NOX_LOAD_HEAVY; 6 VRAM-тяжёлых + flux2-klein = тир Создателя, не качаются при 0)"
  [ "$NOX_LOAD_HEAVY" = 1 ] && L "s4 ВНИМАНИЕ: NOX_LOAD_HEAVY=1 задан явно — тир Создателя включён вызывающим"
  ( CUDA_VISIBLE_DEVICES="" NOX_VRAM_SAFE=1 NOX_LOAD_HEAVY="$NOX_LOAD_HEAVY" NOX_LOAD_GPU_TIER=0 NOX_LOAD_UPDATE_DOC=0 nohup setsid bash -c "timeout 10800 bash '$D/load_all_models.sh' > '$R/logs/full_enable_s4_load_models.log' 2>&1; echo \$? > '$RUN/load.rc'" > /dev/null 2>&1 9>&- < /dev/null & )
  sleep 2; mark s4 ok "запущен в фоне; лог logs/full_enable_s4_load_models.log; итог в s9"
}

# ---------- s5 selfwork ----------
s5(){
  [ "$NOX_SKIP_SELFWORK" = 1 ] && { mark s5 skip; return; }
  [ -f "$D/selfwork_load_night.sh" ] || { mark s5 held "нет selfwork_load_night.sh"; return; }
  run timeout 600 bash "$D/selfwork_load_night.sh" > logs/full_enable_s5_selfwork.log 2>&1; local rc=$?
  tail -6 logs/full_enable_s5_selfwork.log | sed 's/^/    /' >> "$REP"; [ $rc = 0 ] && mark s5 ok || mark s5 fail "rc=$rc"
}

# ---------- s6 features P0 (STAGING) ----------
staging_contract_ok(){ # $1=script $2=staging root: поведенческая проверка — скрипт сам подтверждает режим staging и что корень записи = $2 (не поиск слова)
  local f="$1" sr="$2" o srr; grep -q -- '--check' "$f" || return 1   # старый скрипт без --check не запускаем вслепую (--check у него бы выполнил всё)
  mkdir -p "$sr"; srr=$(realpath -m "$sr"); o=$(NOX_ROOT="$R" NOX_STAGING=1 NOX_APPLY=0 NOX_APPLIED=false NOX_STAGING_ROOT="$sr" NOX_STAGE_ROOT="$sr" timeout 30 bash "$f" --check 2>&1)
  printf '%s\n' "$o" | grep -qx 'CHECK_OK' && printf '%s\n' "$o" | grep -qx 'MODE=staging' && printf '%s\n' "$o" | grep -qx "WRITE_ROOT=$srr"
}
s6(){
  [ "$NOX_SKIP_FEATURES" = 1 ] && { mark s6 skip; return; }
  local f="$D/integrate_features_P0.sh"; [ -f "$f" ] || { mark s6 held "нет integrate_features_P0.sh"; return; }
  local SR="$R/state/staging/features_P0" W0 W1 V0 V1; mkdir -p "$SR"
  staging_contract_ok "$f" "$SR" || { mark s6 held "скрипт не подтвердил staging-контракт (--check: MODE=staging, WRITE_ROOT=$SR) — не запускаю вслепую"; return; }
  W0=$(git -C webserve rev-parse HEAD 2>/dev/null); V0=$(git -C webserve_redesign rev-parse HEAD 2>/dev/null)
  NOX_STAGING=1 NOX_APPLY=0 NOX_APPLIED=false NOX_STAGING_ROOT="$SR" NOX_STAGE_ROOT="$SR" run timeout 1800 bash "$f" > logs/full_enable_s6_features_P0.log 2>&1; local rc=$?
  W1=$(git -C webserve rev-parse HEAD 2>/dev/null); V1=$(git -C webserve_redesign rev-parse HEAD 2>/dev/null)
  [ "$W0$V0" = "$W1$V1" ] && L "s6 web-live не изменён features-скриптом" || L "s6 ВНИМАНИЕ: HEAD веба изменился ($W0/$V0 -> $W1/$V1)"
  tail -8 logs/full_enable_s6_features_P0.log | sed 's/^/    /' >> "$REP"; [ $rc = 0 ] && mark s6 ok || mark s6 fail "rc=$rc"
}

# ---------- s7 иллюстрации ----------
s7(){
  [ -f "$D/night/nox_night_probe.sh" ] && run timeout 300 bash "$D/night/nox_night_probe.sh" illustrate > logs/full_enable_s7_illustrate.log 2>&1
  local A; A=$(curl -s -m240 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"объясни схемой, как работает каскад NOX","source":"owner","depth":1}' 2>/dev/null)
  printf '%s' "$A" | "$PY" -I -c "import sys,json;d=json.load(sys.stdin);print('    illustrate: path=%s illustrated=%s answer_len=%d mermaid=%s'%(d.get('path'),d.get('illustrated'),len(d.get('final') or ''),'\`\`\`mermaid' in (d.get('final') or '')))" >> "$REP" 2>&1 || L "s7 /chat не вернул JSON"
  [ -f "$R/state/night/probe_illustrate.json" ] && L "s7 probe_illustrate.json: $(head -c 300 "$R/state/night/probe_illustrate.json" | tr '\n' ' ')"
  mark s7 ok "(информативная самопроверка; сбой иллюстрации не блокирует: фоллбэк = ответ без неё)"
}

# ---------- s8 критик (opt-in) ----------
s8(){
  [ "$NOX_ENABLE_CRITIC" = 1 ] || { mark s8 skip "критик CompassVerifier выключен (NOX_ENABLE_CRITIC=0, opt-in)"; return; }
  local W="$R/models/mx/compassverifier"; ls "$W"/*.safetensors >/dev/null 2>&1 || { mark s8 held "веса CompassVerifier ещё не на диске ($W) — после s4"; return; }
  [ "$(awk '/MemAvailable/{printf "%d",$2/1048576}' /proc/meminfo)" -ge 20 ] || { mark s8 held "ОЗУ < 20 ГБ свободно (fp32 3B ~13 ГБ)"; return; }
  pgrep -f mx_compassverifier_critic.py >/dev/null || ( NOX_CV_DEVICE=cpu nohup setsid "$PY" "$D/mx_compassverifier_critic.py" --port 8765 > logs/compassverifier.log 2>&1 9>&- < /dev/null & )
  wait_url http://127.0.0.1:8765/ 240 || { mark s8 fail "критик не поднялся"; return; }
  "$PY" -I -c "import json,os;p=os.environ['NOX_ROOT']+'/state/nox_env.json';d=json.load(open(p));d['NOX_CRITIC_URL']='http://127.0.0.1:8765/score';json.dump(d,open(p,'w'),ensure_ascii=False,indent=1)"
  mark s8 ok "NOX_CRITIC_URL записан в nox_env.json; вступит в силу при следующем рестарте мозга (откат: убрать ключ и рестарт)"
}

# ---------- s9 итог ----------
s9(){
  if [ -f "$DN/s4.ok" ]; then
    L "s9 жду фоновый load_all_models (до дедлайна)"; while [ ! -f "$RUN/load.rc" ] && [ "$(date +%s)" -lt "$DEADLINE" ]; do sleep 60; done
    [ -f "$RUN/load.rc" ] && { L "s9 load_all_models rc=$(cat "$RUN/load.rc"); отчёт $R/state/load_all_models_report.json"; tail -10 "$R/logs/full_enable_s4_load_models.log" | sed 's/^/    /' >> "$REP"; } || L "s9 load_all_models ещё идёт (дедлайн) — продолжает в фоне"
  fi
  local B1; B1=$(body_sig); [ "$B0" = "$B1" ] && L "итог: тело :8104 не тронуто (pids: $B1)" || L "итог: ВНИМАНИЕ pid тела: $B0 -> $B1"
  L "итог: мозг :8790=$(brain_ok && echo OK || echo НЕТ) веб :8080=$(http_ok http://127.0.0.1:8080/ && echo OK || echo НЕТ) ветка веба=$(head -1 state/web_branch 2>/dev/null || echo web-live)"
  L "сентинелы: $(ls "$DN" | tr '\n' ' ')"
  "$PY" -I -c "import json,os,sys;dn=sys.argv[1];json.dump({'run':sys.argv[2],'steps':sorted(os.listdir(dn)),'ts':sys.argv[3]},open(sys.argv[4],'w'),ensure_ascii=False,indent=1)" "$DN" "$TS" "$(date -u +%FT%TZ)" "$O/last_summary.json" 2>/dev/null
  touch "$O/last_run_done"; L "=== FULL ENABLE конец run=$TS ==="
}

step(){ local n="$1"; shift; [ "$(date +%s)" -ge "$DEADLINE" ] && { mark "$n" skip "дедлайн 6ч"; return; }; "$n" || mark "$n" fail "исключение"; }
step s0; step s1; step s2
if [ -f "$DN/s2.ok" ]; then step s3; else mark s3 held "каскад s2 не прошёл — веб-редизайн не трогаем"; fi
step s4; step s5; step s6; step s7; step s8; s9
