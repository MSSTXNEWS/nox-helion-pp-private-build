#!/usr/bin/env bash
# NOX: доустановка точечных спецов (улучшенные готовые сборки). Безопасно: место проверяется, что не влезет — пропуск.
# Рисование/тёплое/ядро не трогаются. Качает в models/specialists/.
set -u
N=/workspace/nox
PY="$N/venv/bin/python"; [ -x "$PY" ] || PY=python3
HF="$N/venv/bin/hf"; [ -x "$HF" ] || HF="$(command -v hf || true)"
HFC="$N/venv/bin/huggingface-cli"; [ -x "$HFC" ] || HFC="$(command -v huggingface-cli || true)"
"$PY" -m pip -q install -U "huggingface_hub[hf_transfer]" 2>/dev/null
export HF_HUB_ENABLE_HF_TRANSFER=1
DL="$N/models/specialists"; mkdir -p "$DL"
MARGIN=8
avail(){ df -Pk "$N" | awk 'NR==2{printf "%d",$4/1048576}'; }
echo "== ДИСК ==" ; df -h "$N" | tail -1

# имя|репо|include|~ГБ  (мелкие-первыми; смесь gguf и transformers)
SPECS=(
"nli-deberta|MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7||1"
"bge-reranker|BAAI/bge-reranker-v2-m3||1"
"genfuser|llm-blender/gen_fuser_3b||3"
"bge-m3|BAAI/bge-m3||3"
"qwen25-math-7b|bartowski/Qwen2.5-Math-7B-Instruct-GGUF|*Q4_K_M*|5"
"skywork-reward-v2-4b|Skywork/Skywork-Reward-V2-Qwen3-4B||8"
)
dl(){ # repo include dir
  if [ -n "$2" ]; then
    { [ -n "$HF" ] && "$HF" download "$1" --include "$2" --local-dir "$3"; } || "$HFC" download "$1" --include "$2" --local-dir "$3"
  else
    { [ -n "$HF" ] && "$HF" download "$1" --local-dir "$3"; } || "$HFC" download "$1" --local-dir "$3"
  fi
}
for row in "${SPECS[@]}"; do
  IFS='|' read -r name repo pat gb <<<"$row"
  tgt="$DL/$name"
  if [ -d "$tgt" ] && [ -n "$(ls -A "$tgt" 2>/dev/null)" ]; then echo "[есть] $name"; continue; fi
  need=$(( gb + MARGIN )); free=$(avail)
  if [ "$free" -lt "$need" ]; then echo "[СТОП место] $name: нужно ~${gb}ГБ, свободно ${free}ГБ — пропуск"; continue; fi
  echo "=== качаю $name ($repo) ==="
  mkdir -p "$tgt"
  if dl "$repo" "$pat" "$tgt"; then echo "[ok] $name"; else echo "[FAIL] $name (возможно gated/нужен токен) — пропуск"; rmdir "$tgt" 2>/dev/null; fi
done
echo "== ИТОГ спецов ==" ; du -sh "$DL"/* 2>/dev/null
echo "== ДИСК ==" ; df -h "$N" | tail -1
echo "Готово. Пришли вывод Claude. Gated-модели (ShieldGemma и т.п.) добавлю отдельно, если нужен HF-токен."
