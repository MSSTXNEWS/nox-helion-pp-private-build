#!/usr/bin/env bash
# NOX Council setup. Безопасно: НИЧЕГО не удаляет; качает только то, что влезает с запасом.
# Рисование (flux/draw/invoke/comfy) и тёплые веса (warm) НЕ трогаются.
set -u
N=/workspace/nox
PY="$N/venv/bin/python"; [ -x "$PY" ] || PY=python3
HF="$N/venv/bin/hf";               [ -x "$HF" ]  || HF="$(command -v hf || true)"
HFC="$N/venv/bin/huggingface-cli";  [ -x "$HFC" ] || HFC="$(command -v huggingface-cli || true)"
"$PY" -m pip -q install -U "huggingface_hub[hf_transfer]" 2>/dev/null
export HF_HUB_ENABLE_HF_TRANSFER=1
DL="$N/models/big/council"; mkdir -p "$DL"
MARGIN=15   # ГБ всегда оставить свободным
avail(){ df -Pk "$N" | awk 'NR==2{printf "%d",$4/1048576}'; }

echo "=== ДИСК (старт) ==="; df -h "$N" | tail -1
echo "=== ЧТО ЗАНИМАЕТ МЕСТО (для освобождения) ==="
du -sh "$N"/models/* 2>/dev/null | sort -rh | head -25
echo "=== big вглубь ==="; du -sh "$N"/models/big/*/* 2>/dev/null | sort -rh | head -20

# имя|репо|include|~ГБ  (улучшенные готовые сборки)
COUNCIL=(
"gpt-oss-120b|ggml-org/gpt-oss-120b-GGUF|*mxfp4*|60"
"glm-4.7-flash|unsloth/GLM-4.7-Flash-GGUF|*UD-Q4_K_XL*|20"
"huihui-opus-35b|mradermacher/Huihui-Qwen3.6-35B-A3B-Claude-4.6-Opus-abliterated-i1-GGUF|*i1-Q4_K_M*|21"
"qwen3-32b|unsloth/Qwen3-32B-GGUF|*UD-Q4_K_XL*|20"
"qwq-32b-abl|bartowski/huihui-ai_QwQ-32B-abliterated-GGUF|*Q4_K_M*|20"
)
dl(){ if [ -n "$HF" ]; then "$HF" download "$1" --include "$2" --local-dir "$3" && return 0; fi; "$HFC" download "$1" --include "$2" --local-dir "$3"; }

for row in "${COUNCIL[@]}"; do
  IFS='|' read -r name repo pat gb <<<"$row"
  tgt="$DL/$name"
  if [ -d "$tgt" ] && [ -n "$(ls -A "$tgt" 2>/dev/null)" ]; then echo "[есть] $name — пропуск"; continue; fi
  need=$(( gb + MARGIN )); free=$(avail)
  if [ "$free" -lt "$need" ]; then
    echo "[СТОП место] $name: нужно ~${gb}ГБ (+запас ${MARGIN}), свободно ${free}ГБ. Освободи и перезапусти."
    continue
  fi
  echo "=== качаю $name  ($repo  $pat) ==="
  mkdir -p "$tgt"
  if dl "$repo" "$pat" "$tgt"; then echo "[ok] $name"; else echo "[FAIL] $name — проверь репо/паттерн"; rmdir "$tgt" 2>/dev/null; fi
done
echo "=== ИТОГ Совета ==="; du -sh "$DL"/* 2>/dev/null
echo "=== ДИСК (конец) ==="; df -h "$N" | tail -1
echo "Готово. Рисование и тёплые веса не тронуты. Пришли этот вывод Claude."
