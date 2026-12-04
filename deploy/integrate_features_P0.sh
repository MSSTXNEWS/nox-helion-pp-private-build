#!/bin/bash
# =====================================================================================================
# NOX integrate_features_P0.sh — максимум БЕЗОПАСНЫХ готовых фич за один идемпотентный проход.
# Только CPU/RAM (0 ГБ VRAM; сервисы стартуют с CUDA_VISIBLE_DEVICES=""). Ничего не удаляет, не трогает live-сервисы
# (razum/gateway/llama-*/веб), не пушит в web-live, не обучает, секретов не использует.
# Скачанное = НЕДОВЕРЕННЫЕ данные: своя пустая папка, sha (HF lfs / npm integrity), манифест state/*_manifest.json, не исполняется.
# Любой сбой сети/пакета = SKIP+лог, скрипт никогда не падает целиком. Лог: logs/integrate_features.txt
# РЕЖИМ ПО УМОЛЧАНИЮ = STAGING: ВСЕ записи идут под $NOX_STAGING_ROOT (по умолч. $NOX_ROOT/state/staging/features_P0). Живые webserve/ razum/ модели/порты :8861 :8862/watchdog НЕ трогаются.
# Живое применение — только при ЯВНОМ NOX_APPLY=1 И NOX_STAGING=0 (оба). Любое другое сочетание = staging.
# Проверка по поведению (не по слову в тексте): bash integrate_features_P0.sh --check  -> печатает MODE= и WRITE_ROOT=, проверяет что все целевые пути резолвятся ВНУТРИ корня записи, ничего не пишет.
# После staging-прогона сверяются sha живого webserve/index.html и листинг live razum/: изменились -> VIOLATION, rc=4.
# Запуск: bash deploy/integrate_features_P0.sh      (NOX_ROOT=/workspace/nox по умолчанию; NOX_SKIP_PIP=1 / NOX_SKIP_MODELS=1 для частичного прогона)
# =====================================================================================================
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; REPO="$(cd "$HERE/.." && pwd)"
LIVE_ROOT="${NOX_ROOT:-/workspace/nox}"
# --- режим: apply только при явных NOX_APPLY=1 И NOX_STAGING=0; иначе staging ---
APPLY=0; [ "${NOX_APPLY:-0}" = 1 ] && [ "${NOX_STAGING:-1}" = 0 ] && APPLY=1
if [ "$APPLY" = 1 ]; then ROOT="$LIVE_ROOT"; MODE=apply
else ROOT="${NOX_STAGING_ROOT:-${NOX_STAGE_ROOT:-$LIVE_ROOT/state/staging/features_P0}}"; MODE=staging; fi
rp(){ realpath -m -- "$1" 2>/dev/null || readlink -f -- "$1"; }
ROOT_REAL="$(rp "$ROOT")"; LIVE_REAL="$(rp "$LIVE_ROOT")"
# assert_in_root <path>: путь (после разрешения симлинков) обязан лежать внутри корня записи, иначе ABORT до любой записи
assert_in_root(){ local r; r="$(rp "$1")"; case "$r" in "$ROOT_REAL"|"$ROOT_REAL"/*) return 0;; esac; echo "ABORT: путь записи $1 -> $r вне корня записи $ROOT_REAL (MODE=$MODE)" >&2; exit 3; }
if [ "$MODE" = staging ]; then
  # staging-корень не должен быть живым корнем, его родителем, и не должен совпадать/лежать внутри живых webserve/razum/models
  case "$LIVE_REAL/" in "$ROOT_REAL/"*) echo "ABORT: staging-корень $ROOT_REAL совпадает с живым корнем или является его родителем" >&2; exit 3;; esac
  for L_ in webserve webserve_redesign razum models venv; do case "$ROOT_REAL/" in "$LIVE_REAL/$L_/"*) echo "ABORT: staging-корень внутри живого $L_" >&2; exit 3;; esac; done
fi
WRITE_DIRS="logs state ops models features feature_dl feature_venv razum webserve"
for d_ in $WRITE_DIRS; do assert_in_root "$ROOT/$d_"; done
if [ "${1:-}" = "--check" ]; then echo "MODE=$MODE"; echo "WRITE_ROOT=$ROOT_REAL"; echo "LIVE_ROOT=$LIVE_REAL"; echo "CHECK_OK"; exit 0; fi
# снимок живого до прогона (для проверки «ничего не тронуто» в staging)
live_snap(){ { sha256sum "$LIVE_ROOT/webserve/index.html" 2>/dev/null; ls -lA --time-style=full-iso "$LIVE_ROOT/razum" 2>/dev/null; } | sha256sum | cut -c1-24; }
LIVE_BEFORE="$(live_snap)"
mkdir -p "$ROOT"/{logs,state,ops,models,features,feature_dl} 2>/dev/null
LOG="$ROOT/logs/integrate_features.txt"; MAN="$ROOT/state/features_manifest.json"; STATUS="$ROOT/state/integrate_features_status.tsv"
VENV="$ROOT/feature_venv"; DL="$ROOT/feature_dl"; : > "$STATUS"
log(){ echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG"; }
ok(){ printf 'WIRED\t%s\t%s\n' "$1" "${2:-}" >> "$STATUS"; log "WIRED   $1 ${2:-}"; }
skip(){ printf 'SKIPPED\t%s\t%s\n' "$1" "${2:-}" >> "$STATUS"; log "SKIPPED $1 -- ${2:-}"; }
dfree(){ df -BG --output=avail "$ROOT" 2>/dev/null | tail -1 | tr -dc 0-9; }
net(){ curl -s -o /dev/null -m 8 -I "$1" 2>/dev/null; [ $? -eq 0 ]; }   # любой HTTP-ответ = хост достижим
log "===== integrate_features_P0 start; MODE=$MODE WRITE_ROOT=$ROOT_REAL (live=$LIVE_REAL) REPO=$REPO ====="
ILL_BEFORE="$(sha256sum "$REPO/deploy/razum/illustrate.py" 2>/dev/null | cut -c1-16)"

# ---------- 0. ПРЕДПОЛЁТ: диск / VRAM / сеть ----------
FREE_GB="$(dfree)"; FREE_GB="${FREE_GB:-0}"
VRAM_FREE="$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1)"
log "preflight: диск свободно ${FREE_GB} ГБ; VRAM свободно ${VRAM_FREE:-n/a} МБ (P0 использует 0); NOX_ILLUSTRATE=${NOX_ILLUSTRATE:-<не задан, по умолчанию 1>}"
for u in pypi.org registry.npmjs.org raw.githubusercontent.com huggingface.co github.com; do if net "https://$u"; then eval "N_$(echo $u | tr .- __)=1"; log "net  $u OK"; else eval "N_$(echo $u | tr .- __)=0"; log "net  $u НЕДОСТУПЕН с этого сервера"; fi; done
PY3="$(command -v python3)"; [ -n "$PY3" ] || { log "нет python3 — выход (ничего не сделано)"; echo "failed: no python3"; exit 0; }
cp -f "$HERE"/features/*.py "$ROOT/features/" 2>/dev/null; ok "features/*.py -> $ROOT/features" "fetch_verified, rerank_svc, voice_svc"

# ---------- 1. ИЗОЛИРОВАННЫЙ venv + pip по одному пакету (живой venv NOX не трогаем) ----------
PIPOK=""
if [ "${NOX_SKIP_PIP:-0}" = 1 ]; then skip "pip-пакеты" "NOX_SKIP_PIP=1"
elif [ "${N_pypi_org:-0}" != 1 ]; then skip "pip-пакеты" "pypi.org недоступен с сервера"
elif [ "$FREE_GB" -lt 8 ]; then skip "pip-пакеты" "мало диска (${FREE_GB} ГБ < 8)"
else
  [ -x "$VENV/bin/python" ] || "$PY3" -m venv "$VENV" >>"$LOG" 2>&1 || skip "feature_venv" "venv не создан (apt install python3-venv?)"
  if [ -x "$VENV/bin/python" ]; then
    "$VENV/bin/python" -m pip install -q --upgrade pip >>"$LOG" 2>&1
    # пакет:назначение  (CPU-колёса; без torch)
    for spec in "flashrank:реранкер ONNX (CPU)" "bm25s:быстрый BM25" "faster-whisper:STT CPU int8" "piper-tts:TTS CPU (GPL-3 — только как отдельный процесс)" "sqlite-vec:векторы в SQLite" "trafilatura:очистка веб-страниц для RAG" "markitdown:PDF/DOCX/HTML -> markdown" "ddgs:веб-поиск (нужна сеть сервера)" "model2vec:статические эмбеддинги CPU" "onnx-asr:STT GigaAM/Whisper ONNX CPU (ru)" "sherpa-onnx:STT/TTS/VAD ONNX CPU (ru-модели)" "kokoro-onnx:TTS Kokoro ONNX CPU" "lingua-language-detector:язык ru/es/en для роутинга STT/TTS" "json-repair:чинит битый JSON от LLM (verifier/critic)" "diskcache:кэш результатов/промптов на диске" "fastembed:эмбеддинги/реранк ONNX CPU (qdrant)" "rerankers:единый API реранкеров"; do
      p="${spec%%:*}"; d="${spec#*:}"
      if "$VENV/bin/python" -m pip install -q --prefer-binary "$p" >>"$LOG" 2>&1; then v="$("$VENV/bin/python" -m pip show "$p" 2>/dev/null | awk '/^Version/{print $2}')"; ok "pip:$p $v" "$d"; PIPOK="$PIPOK $p"
      else skip "pip:$p" "pip install не удался (см. лог)"; fi
    done
  fi
fi
VPY="$VENV/bin/python"; [ -x "$VPY" ] || VPY="$PY3"
FV(){ "$PY3" -I "$ROOT/features/fetch_verified.py" "$@" >>"$LOG" 2>&1; }

# ---------- 2. МОДЕЛИ (HuggingFace; sha по lfs.oid; в свои папки; блок -> SKIP) ----------
mkdir -p "$ROOT/models/rerank" "$ROOT/models/voice/stt" "$ROOT/models/voice/tts"
if [ "${NOX_SKIP_MODELS:-0}" = 1 ]; then skip "модели" "NOX_SKIP_MODELS=1"
elif [ "${N_huggingface_co:-0}" != 1 ]; then skip "модели rerank/stt/tts" "huggingface.co недоступен с сервера (UNVERIFIED путь; скачайте вручную в $ROOT/models/...)"
elif [ "$FREE_GB" -lt 4 ]; then skip "модели" "мало диска (${FREE_GB} ГБ < 4)"
else
  # 2a. реранкер (мультиязычный, Q-ONNX ~100-170 МБ): zip из prithivida/flashrank (URL взят из исходников flashrank 0.2.10)
  if [ ! -d "$ROOT/models/rerank/ms-marco-MultiBERT-L-12" ]; then
    if FV hf prithivida/flashrank "$DL/rerank_MultiBERT" "$ROOT/state/rerank_manifest.json" --only ms-marco-MultiBERT-L-12.zip; then
      "$PY3" -I - "$DL/rerank_MultiBERT/ms-marco-MultiBERT-L-12.zip" "$ROOT/models/rerank" >>"$LOG" 2>&1 <<'PYX' && ok "модель rerank MultiBERT-L-12" "$ROOT/models/rerank" || skip "модель rerank" "распаковка отклонена/сбой"
import sys, zipfile, os
z = zipfile.ZipFile(sys.argv[1]); dst = os.path.realpath(sys.argv[2])
for n in z.namelist():
    t = os.path.realpath(os.path.join(dst, n))
    if not t.startswith(dst + os.sep) and t != dst: raise SystemExit("unsafe path " + n)
    if n.endswith(".py") or n.endswith(".sh"): raise SystemExit("unexpected script in model zip " + n)
z.extractall(dst)
PYX
    else skip "модель rerank" "загрузка не удалась (см. лог); сервис останется на BM25"; fi
  else ok "модель rerank MultiBERT-L-12" "уже есть"; fi
  # 2b. STT: faster-whisper-small (repo из исходников faster-whisper 1.2.1, ~480 МБ)
  if [ ! -f "$ROOT/models/voice/stt/model.bin" ]; then
    if FV hf Systran/faster-whisper-small "$DL/stt_small" "$ROOT/state/voice_manifest.json"; then
      cp "$DL/stt_small"/{model.bin,config.json,tokenizer.json,vocabulary.txt,vocabulary.json,preprocessor_config.json} "$ROOT/models/voice/stt/" 2>/dev/null; [ -f "$ROOT/models/voice/stt/model.bin" ] && ok "модель STT whisper-small" "CPU int8" || skip "модель STT" "model.bin не найден после загрузки"
    else skip "модель STT whisper-small" "загрузка не удалась"; fi
  else ok "модель STT whisper-small" "уже есть"; fi
  # 2c. TTS: piper-голоса ru_RU / en_US (medium, ~60 МБ каждый; rhasspy/piper-voices@v1.0.0 — путь по docs/VOICES.md)
  for loc in "ru_RU:ru" "en_US:en"; do l="${loc%%:*}"; a="${loc#*:}"
    if [ ! -f "$ROOT/models/voice/tts/$a.onnx" ]; then
      if FV piper "$l" "$DL/tts_$a" "$ROOT/state/voice_manifest.json" "$a"; then cp "$DL/tts_$a/$a.onnx" "$DL/tts_$a/$a.onnx.json" "$ROOT/models/voice/tts/" 2>/dev/null && ok "голос piper $l" "$ROOT/models/voice/tts/$a.onnx" || skip "голос piper $l" "копирование не удалось"
      else skip "голос piper $l" "загрузка не удалась"; fi
    else ok "голос piper $l" "уже есть"; fi
  done
fi


# ---------- 2d. NPM-ВИТРИНА (кандидаты для веба): tarball по registry, sha512 integrity сверяется, распаковка в СВОЮ папку; в web-live/webserve НЕ копируется ----------
NPMM="$ROOT/state/npm_manifest.json"; VC="$ROOT/features/web/vendor_candidates"; mkdir -p "$VC" "$DL/npm"
if [ "${NOX_SKIP_NPM:-0}" = 1 ]; then skip "npm-витрина" "NOX_SKIP_NPM=1"
elif [ "${N_registry_npmjs_org:-0}" != 1 ]; then skip "npm-витрина" "registry.npmjs.org недоступен с сервера"
elif ! command -v npm >/dev/null 2>&1; then skip "npm-витрина" "npm не установлен"
else
  echo '[]' > "$NPMM.tmp"
  for pk in katex highlight.js markmap-lib markmap-view @hpcc-js/wasm-graphviz cytoscape svg-pan-zoom @ricky0123/vad-web mermaid marked dompurify; do
    d="$DL/npm/$(echo "$pk" | tr '/@' '__')"; dn="$d.new.$(date +%s)"; mkdir -p "$dn"   # свежая папка на каждый прогон (старые не удаляем)
    ( cd "$dn" && timeout 120 npm pack --silent --ignore-scripts "$pk" >/dev/null 2>>"$LOG" ) ; tgz="$(ls "$dn"/*.tgz 2>/dev/null | head -1)"
    if [ -z "$tgz" ]; then skip "npm:$pk" "npm pack не удался"; continue; fi
    want="$(timeout 40 npm view "$pk" dist.integrity 2>/dev/null)"; got="sha512-$(openssl dgst -sha512 -binary "$tgz" 2>/dev/null | base64 -w0)"
    if [ -n "$want" ] && [ "$want" = "$got" ]; then
      ver="$(tar -xzOf "$tgz" package/package.json 2>/dev/null | "$PY3" -I -c 'import sys,json;print(json.load(sys.stdin).get("version","?"))' 2>/dev/null)"
      t="$VC/$(echo "$pk" | tr '/@' '__')-$ver"; mkdir -p "$t"; tar -xzf "$tgz" -C "$t" --no-same-owner --no-same-permissions 2>>"$LOG" && \
        "$PY3" -I - "$NPMM.tmp" "$pk" "$ver" "$got" "$t" <<'PYN'
import sys,json; f,pk,v,i,t=sys.argv[1:6]; m=json.load(open(f)); m.append({"pkg":pk,"version":v,"integrity":i,"dir":t,"untrusted":True,"wired":False}); json.dump(m,open(f,"w"),indent=1)
PYN
      ok "npm:$pk $ver" "integrity OK -> $t (кандидат; в web-live не копируется)"
    else skip "npm:$pk" "integrity не совпал/не получен — отклонено, файлы оставлены в $dn (не исполняются)"; fi
  done
  mv -f "$NPMM.tmp" "$NPMM" 2>/dev/null
fi

# ---------- 3. СЕРВИСЫ (CPU, 127.0.0.1, nohup, свои pid; существующие не трогаем) ----------
startsvc(){ # name port script
  local n="$1" p="$2" s="$3"
  if curl -s -m3 "http://127.0.0.1:$p/health" 2>/dev/null | grep -q .; then ok "svc:$n :$p" "уже отвечает"; return; fi
  if ss -ltn 2>/dev/null | grep -q ":$p "; then skip "svc:$n :$p" "порт занят чужим процессом"; return; fi
  ( cd "$ROOT/features" && CUDA_VISIBLE_DEVICES="" NOX_ROOT="$ROOT" nohup "$VPY" "$s" >"$ROOT/logs/$n.log" 2>&1 & echo $! >"$ROOT/ops/$n.pid" )
  for i in 1 2 3 4 5 6 7 8; do sleep 1; curl -s -m3 "http://127.0.0.1:$p/health" 2>/dev/null | grep -q . && { ok "svc:$n :$p" "CPU-only; $(curl -s -m3 http://127.0.0.1:$p/health | cut -c1-120)"; return; }; done
  skip "svc:$n :$p" "не поднялся (см. $ROOT/logs/$n.log)"
}
if [ "$MODE" != apply ]; then
  # staging: живые порты/процессы не трогаем; проверяем только что сервисные файлы компилируются
  for f_ in rerank_svc.py voice_svc.py; do "$PY3" -I -m py_compile "$ROOT/features/$f_" 2>>"$LOG" && ok "svc-файл $f_ компилируется" "staging: сервис НЕ запущен (apply-only)" || skip "svc-файл $f_" "py_compile не прошёл"; done
else
startsvc nox_rerank 8861 rerank_svc.py
startsvc nox_voice 8862 voice_svc.py
# микро-вотчдог ТОЛЬКО для этих двух сервисов (не трогает остальное)
if [ ! -f "$ROOT/ops/features_wd.pid" ] || ! kill -0 "$(cat "$ROOT/ops/features_wd.pid" 2>/dev/null)" 2>/dev/null; then
cat > "$ROOT/ops/features_wd.sh" <<WD
#!/bin/bash
cd "$ROOT/features"
while true; do
  curl -s -m4 http://127.0.0.1:8861/health >/dev/null 2>&1 || ( CUDA_VISIBLE_DEVICES="" nohup "$VPY" rerank_svc.py >"$ROOT/logs/nox_rerank.log" 2>&1 & )
  curl -s -m4 http://127.0.0.1:8862/health >/dev/null 2>&1 || ( CUDA_VISIBLE_DEVICES="" nohup "$VPY" voice_svc.py >"$ROOT/logs/nox_voice.log" 2>&1 & )
  sleep 45
done
WD
chmod +x "$ROOT/ops/features_wd.sh"; nohup bash "$ROOT/ops/features_wd.sh" >/dev/null 2>&1 & echo $! > "$ROOT/ops/features_wd.pid"; ok "features watchdog" "pid $(cat "$ROOT/ops/features_wd.pid")"
else ok "features watchdog" "уже работает"; fi
fi   # MODE=apply

# ---------- 4. ВЕБ-ОВЕРЛЕЙ: echarts в чате + карточный вид (локально в webserve; web-live НЕ трогаем) ----------
cat > "$ROOT/ops/reapply_web_overlay.sh" <<'RW'
#!/bin/bash
# идемпотентно; запускать после serve_web_8080.sh (он делает reset webserve к web-live и стирает оверлей)
ROOT="${NOX_ROOT:-/workspace/nox}"; W="$ROOT/webserve"; SRC="$ROOT/features/web"
[ -f "$W/index.html" ] || { echo "webserve/index.html нет"; exit 0; }
[ -f "$W/vendor/echarts/echarts.min.js" ] || echo "ВНИМАНИЕ: vendor/echarts нет — графики не отрисуются (блок останется кодом)"
cp -f "$SRC/nox-plus.js" "$SRC/nox-plus.css" "$W/src/" || exit 0
grep -q 'nox-plus.js' "$W/index.html" && { echo "overlay уже в index.html"; exit 0; }
[ -f "$W/index.html.bak_nox_plus" ] || cp "$W/index.html" "$W/index.html.bak_nox_plus"
python3 -I - "$W/index.html" <<'PY'
import sys; p=sys.argv[1]; s=open(p,encoding="utf-8").read()
tag='<link rel="stylesheet" href="./src/nox-plus.css"><script type="module" src="./src/nox-plus.js"></script>\n'
i=s.rfind("</body>"); s=(s[:i]+tag+s[i:]) if i>=0 else s+"\n"+tag
open(p,"w",encoding="utf-8").write(s); print("overlay вставлен")
PY
RW
chmod +x "$ROOT/ops/reapply_web_overlay.sh"; mkdir -p "$ROOT/features/web"; cp -f "$HERE"/features/web/nox-plus.* "$ROOT/features/web/"
if [ "$MODE" != apply ]; then   # staging: оверлей на КОПИИ живого index.html внутри staging-корня; живой webserve только читается
  if [ -f "$LIVE_ROOT/webserve/index.html" ]; then
    mkdir -p "$ROOT/webserve/src"; assert_in_root "$ROOT/webserve/index.html"; cp -f "$LIVE_ROOT/webserve/index.html" "$ROOT/webserve/index.html"
    [ -d "$LIVE_ROOT/webserve/vendor" ] && { mkdir -p "$ROOT/webserve/vendor"; cp -rn "$LIVE_ROOT/webserve/vendor/." "$ROOT/webserve/vendor/" 2>/dev/null; }
    OUT="$(NOX_ROOT="$ROOT" bash "$ROOT/ops/reapply_web_overlay.sh" 2>&1 | tr '\n' ' ')"; log "overlay (staging-копия): $OUT"
    grep -q 'nox-plus.js' "$ROOT/webserve/index.html" && ok "web: оверлей на staging-копии" "$ROOT/webserve/index.html (живой webserve не тронут)" || skip "web overlay" "staging-копия не изменена"
  else skip "web overlay" "живого webserve/index.html нет — нечего копировать для превью"; fi
elif [ -f "$ROOT/webserve/index.html" ]; then
  OUT="$(bash "$ROOT/ops/reapply_web_overlay.sh" 2>&1 | tr '\n' ' ')"; log "overlay: $OUT"
  grep -q 'nox-plus.js' "$ROOT/webserve/index.html" && ok "web: echarts-в-чате + карточный CSS" "бэкап index.html.bak_nox_plus; после serve_web_8080.sh запусти ops/reapply_web_overlay.sh" || skip "web overlay" "index.html не изменён"
else skip "web overlay" "$ROOT/webserve/index.html нет (веб ещё не развернут?)"; fi
[ -f "$ROOT/webserve/vendor/echarts/echarts.min.js" ] || skip "vendor/echarts для чата" "файла нет в webserve (проверь web-live vendor)"

# ---------- 5. ПРОБА llama-server (какие флаги скорости реально есть в ЭТОЙ сборке; ничего не запускаем) ----------
LS="$(command -v llama-server 2>/dev/null)"; [ -n "$LS" ] || LS="$(find "$ROOT" -maxdepth 5 -type f -name llama-server 2>/dev/null | head -1)"
if [ -n "$LS" ]; then
  "$LS" --help 2>&1 | grep -iE 'cache-reuse|cache-prompt|slot-save|spec|draft|lookup|ngram|parallel|cont-batching|--mlock|--no-mmap|ctx-checkpoint|swa|kv-unified' | cut -c1-170 > "$ROOT/ops/llama_speed_flags_available.txt"
  ok "проба флагов llama-server" "$(wc -l < "$ROOT/ops/llama_speed_flags_available.txt") строк -> ops/llama_speed_flags_available.txt (решение о перезапуске тела — за владельцем)"
else skip "проба флагов llama-server" "бинарь не найден"; fi

# ---------- 6. ФЛАГИ ВКЛЮЧЕНИЯ (файл; в razum сам не подмешивается) ----------
cat > "$ROOT/ops/features.env" <<ENV
# source перед запуском razum, чтобы включить; NOX_ILLUSTRATE этим файлом НЕ задаётся (его решает владелец)
export NOX_RERANK=1          # nox_boost.rerank -> :8861
export NOX_RERANK_PORT=8861
export NOX_PARALLEL=1        # nox_boost.pmap параллельные вызовы советников
export NOX_VOICE_PORT=8862
ENV
ok "ops/features.env" "флаги NOX_RERANK/NOX_PARALLEL (адаптер deploy/razum/nox_boost.py)"
mkdir -p "$ROOT/razum"; assert_in_root "$ROOT/razum/nox_boost.py"; cp -f "$REPO/deploy/razum/nox_boost.py" "$ROOT/razum/" 2>/dev/null && ok "nox_boost.py -> $ROOT/razum" "лежит рядом с brain; подключение 1 строкой в smart_chat — решение владельца" || skip "nox_boost.py -> razum" "$ROOT/razum нет (razum_up.sh синхронизирует из репо)"

# ---------- 7. САМОТЕСТ ----------
log "----- самотест -----"
if [ "$MODE" = apply ]; then
RR="$(curl -s -m8 -X POST http://127.0.0.1:8861/rerank -H 'Content-Type: application/json' -d '{"query":"столица франции","passages":["Берлин — столица Германии","Париж — столица Франции","кошки любят молоко"],"top_k":2}' 2>/dev/null)"
echo "$RR" | grep -q '"results"' && ok "TEST rerank" "$(echo "$RR" | cut -c1-150)" || skip "TEST rerank" "нет ответа"
curl -s -m5 http://127.0.0.1:8862/health | grep -q stt && ok "TEST voice health" "$(curl -s -m5 http://127.0.0.1:8862/health | cut -c1-160)" || skip "TEST voice health" "нет ответа"
else skip "TEST rerank/voice live" "staging: службы не запускались"; fi
# поведенческая проверка staging: живое не изменилось
if [ "$MODE" = staging ]; then LIVE_AFTER="$(live_snap)"; if [ "$LIVE_BEFORE" = "$LIVE_AFTER" ]; then ok "TEST живые webserve/razum не тронуты" "$LIVE_AFTER"; else log "VIOLATION: живые webserve/razum изменились во время staging-прогона ($LIVE_BEFORE -> $LIVE_AFTER)"; echo "P0_FEATURES_VIOLATION live changed"; exit 4; fi; fi
ILL_AFTER="$(sha256sum "$REPO/deploy/razum/illustrate.py" 2>/dev/null | cut -c1-16)"
[ "$ILL_BEFORE" = "$ILL_AFTER" ] && ok "TEST illustrate.py не тронут" "NOX_ILLUSTRATE=${NOX_ILLUSTRATE:-1 (по умолчанию)}" || skip "TEST illustrate.py" "ИЗМЕНИЛСЯ — проверить!"
W=$(grep -c '^WIRED' "$STATUS"); S=$(grep -c '^SKIPPED' "$STATUS")
echo; echo "================ ИТОГ integrate_features_P0 ================" | tee -a "$LOG"
echo "WIRED ($W):" | tee -a "$LOG"; grep '^WIRED' "$STATUS" | cut -f2,3 | sed 's/\t/  —  /; s/^/  + /' | tee -a "$LOG"
echo "SKIPPED ($S):" | tee -a "$LOG"; grep '^SKIPPED' "$STATUS" | cut -f2,3 | sed 's/\t/  —  /; s/^/  - /' | tee -a "$LOG"
echo "лог: $LOG ; манифесты: $ROOT/state/*_manifest.json ; статус: $STATUS" | tee -a "$LOG"
echo "ДАЛЬШЕ (по желанию владельца): source $ROOT/ops/features.env ; после serve_web_8080.sh -> bash $ROOT/ops/reapply_web_overlay.sh ; VRAM-часть: deploy/integrate_features_VRAM_optional.sh" | tee -a "$LOG"
echo "P0_FEATURES_DONE mode=$MODE root=$ROOT_REAL wired=$W skipped=$S"
exit 0
