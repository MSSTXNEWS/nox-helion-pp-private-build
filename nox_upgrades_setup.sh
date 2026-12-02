#!/usr/bin/env bash
# NOX: скачать+интегрировать апгрейды (память/знания/разум). Мелкие модели + лёгкие фреймворки.
# Безопасно: место проверяется, что не влезет — пропуск; рисование/тёплое/ядро не трогаются.
set -u
N=/workspace/nox
PY="$N/venv/bin/python"; [ -x "$PY" ] || PY=python3
HF="$N/venv/bin/hf"; [ -x "$HF" ] || HF="$(command -v hf || true)"
HFC="$N/venv/bin/huggingface-cli"; [ -x "$HFC" ] || HFC="$(command -v huggingface-cli || true)"
export HF_HUB_ENABLE_HF_TRANSFER=1
DL="$N/models/upgrades"; mkdir -p "$DL"
MARGIN=5
avail(){ df -Pk "$N" | awk 'NR==2{printf "%d",$4/1048576}'; }
echo "== ДИСК ==" ; df -h "$N" | tail -1

echo "########## 1/2 МОДЕЛИ (мелкие, со проверкой места) ##########"
# имя|репо|include|~ГБ
M=(
"qwen3-embed-0.6b|Qwen/Qwen3-Embedding-0.6B-GGUF|*Q8_0*|1"
"bge-reranker-v2-m3|BAAI/bge-reranker-v2-m3||3"
"llmlingua2|microsoft/llmlingua-2-bert-base-multilingual-cased-meta-llama-3-70b||1"
"qwen3guard-0.6b|Qwen/Qwen3Guard-Gen-0.6B||2"
"skywork-reward-1.7b|Skywork/Skywork-Reward-V2-Qwen3-1.7B||4"
"minicheck-t5|lytang/MiniCheck-Flan-T5-Large||1"
)
dl(){ if [ -n "$2" ]; then { [ -n "$HF" ] && "$HF" download "$1" --include "$2" --local-dir "$3"; } || "$HFC" download "$1" --include "$2" --local-dir "$3"; else { [ -n "$HF" ] && "$HF" download "$1" --local-dir "$3"; } || "$HFC" download "$1" --local-dir "$3"; fi; }
for row in "${M[@]}"; do
  IFS='|' read -r name repo pat gb <<<"$row"; tgt="$DL/$name"
  [ -d "$tgt" ] && [ -n "$(ls -A "$tgt" 2>/dev/null)" ] && { echo "[есть] $name"; continue; }
  need=$(( gb + MARGIN )); free=$(avail)
  [ "$free" -lt "$need" ] && { echo "[СТОП место] $name: нужно ~${gb}ГБ, своб ${free}ГБ — пропуск"; continue; }
  echo "=== $name ($repo) ==="; mkdir -p "$tgt"
  if dl "$repo" "$pat" "$tgt"; then echo "[ok] $name"; else echo "[FAIL] $name (проверь repo id / gated) — пропуск"; rmdir "$tgt" 2>/dev/null; fi
done

echo "########## 2/2 ЛЁГКИЕ ФРЕЙМВОРКИ (pip) ##########"
"$PY" -m pip -q install -U mem0ai lancedb llmlingua trafilatura 2>&1 | tail -3 || echo "(часть pip не встала — не критично)"
echo "Тяжёлые (crawl4ai+playwright, graphiti-core, smolagents, SearXNG-docker) ставлю отдельным шагом — они крупнее, не рискую диском сейчас."

echo "== ИТОГ ==" ; du -sh "$DL"/* 2>/dev/null; df -h "$N" | tail -1
echo "Готово. Пришли вывод Claude — впаиваю память/RAG/критика в связку."
