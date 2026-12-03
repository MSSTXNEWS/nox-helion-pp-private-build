#!/bin/bash
# NOX rebuild_llamacpp: пересборка llama.cpp под Turing sm_75 (разблокирует KV-q8 -ctk, --cache-reuse, MTP).
# Бэкап бинарей .bak_<ts> -> сборка в отдельном каталоге -> копирование ТОЛЬКО при успехе. Идемпотентно.
# Провал/нет сети/нет nvcc -> рабочий бинарь не тронут, честный HOLD в state/llamacpp_build.log, exit 0.
# Swap НЕ перезапускает (отдельный шаг после проверки). Env: NOX_ROOT, NOX_LLAMA_SRC, NOX_CUDA_ARCH(75), NOX_LLAMA_REPO.
R="${NOX_ROOT:-/workspace/nox}"; BIN="$R/bin"; SRC="${NOX_LLAMA_SRC:-$R/src/llama.cpp}"
ARCH="${NOX_CUDA_ARCH:-75}"; REPO="${NOX_LLAMA_REPO:-https://github.com/ggml-org/llama.cpp}"
LOG="$R/state/llamacpp_build.log"; TS=$(date +%s); BAKED=0
mkdir -p "$R/state" "$BIN" "$(dirname "$SRC")" 2>/dev/null
: > "$LOG"
say(){ echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
hold(){ say "HOLD: $1"; say "ИНСТРУКЦИЯ: $2"; say "Рабочий бинарь не тронут."; exit 0; }
say "=== rebuild_llamacpp start (sm_$ARCH) ==="
command -v git >/dev/null || hold "нет git" "установить git и повторить: bash deploy/rebuild_llamacpp.sh"
command -v cmake >/dev/null || hold "нет cmake" "apt-get install -y cmake build-essential"
command -v nvcc >/dev/null || [ -x /usr/local/cuda/bin/nvcc ] || hold "нет nvcc (CUDA toolkit)" "установить cuda-toolkit или export PATH=/usr/local/cuda/bin:\$PATH, повторить"
[ -x /usr/local/cuda/bin/nvcc ] && export PATH="/usr/local/cuda/bin:$PATH"
# 1. бэкап текущих бинарей (до любых действий)
for f in "$BIN"/llama-*; do
  [ -f "$f" ] || continue; case "$f" in *.bak_*) continue;; esac
  cp -p "$f" "$f.bak_$TS" && BAKED=$((BAKED+1))
done
say "бэкап: $BAKED файл(ов) -> $BIN/llama-*.bak_$TS"
# 2. исходники
if [ -d "$SRC/.git" ]; then
  git -C "$SRC" pull --ff-only >>"$LOG" 2>&1 || say "WARN: pull не удался, собираю из текущего checkout"
else
  git clone --depth 1 "$REPO" "$SRC" >>"$LOG" 2>&1 || hold "git clone не удался (сеть/прокси)" "проверить доступ к github.com, затем: bash deploy/rebuild_llamacpp.sh (или положить исходники в $SRC)"
fi
VER=$(git -C "$SRC" describe --tags --always 2>/dev/null || git -C "$SRC" rev-parse --short HEAD 2>/dev/null)
say "версия исходников: $VER"
# 3. сборка (во внутреннем build, живые бинари не затрагиваются)
cd "$SRC" || hold "нет $SRC" "проверить путь"
if ! { cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="$ARCH" -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release >>"$LOG" 2>&1 \
     && cmake --build build -j"$(nproc)" --config Release >>"$LOG" 2>&1; }; then
  say "FAIL: сборка не удалась (хвост лога выше). Бэкап .bak_$TS на месте, рабочий бинарь НЕ изменён."; exit 0
fi
NS="$SRC/build/bin/llama-server"; NC="$SRC/build/bin/llama-cli"
[ -x "$NS" ] || { say "FAIL: нет $NS после сборки. Рабочий бинарь НЕ изменён."; exit 0; }
# 4. проверка нового бинаря ДО копирования
HELP=$("$NS" --help 2>&1); [ -z "$HELP" ] && { say "FAIL: новый llama-server не запускается. Рабочий бинарь НЕ изменён."; exit 0; }
# 5. установка (атомарно через mv)
for b in "$NS" "$NC"; do
  [ -x "$b" ] || continue; n=$(basename "$b"); cp -p "$b" "$BIN/$n.new" && mv -f "$BIN/$n.new" "$BIN/$n" && say "установлен $BIN/$n"
done
# 6. отчёт по флагам
for fl in "-ctk" "--cache-reuse" "draft-mtp"; do
  if echo "$HELP" | grep -q -- "$fl"; then say "флаг $fl: ПОДДЕРЖАН"; else say "флаг $fl: НЕТ (HOLD, не включать)"; fi
done
say "версия: $("$BIN/llama-server" --version 2>&1 | head -2 | tr '\n' ' ')"
say "=== готово. Рестарт swap НЕ выполнен: проверить и перезапустить отдельно. Откат: cp $BIN/llama-server.bak_$TS $BIN/llama-server ==="
exit 0
