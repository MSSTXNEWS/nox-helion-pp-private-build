#!/usr/bin/env bash
# Слияние Qwen3.5-4B с экспертами (Uni-merge, CADS-Flow). Linux, NVIDIA 24+ ГБ.
# Запуск:  bash zor-merge.sh check   — только проверка, ничего не сливает
#          bash zor-merge.sh run     — слияние и сборка GGUF Q4_K_M
# Мало диска: VARIANTS=code bash zor-merge.sh run  (только эксперты по коду, ~50 ГБ)
set -euo pipefail
MODE="${1:-check}"
W="${WORK:-$PWD/zor-merge}"
GPU="${GPU:-0}"
VARIANTS="${VARIANTS:-full code codereason}"
NEED=120; [ "$VARIANTS" = code ] && NEED=50
[ "$MODE" = check ] || [ "$MODE" = run ] || { echo "check | run"; exit 1; }
mkdir -p "$W"; cd "$W"

nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv
FREE=$(df -BG --output=avail "$W" | tail -1 | tr -dc 0-9)
[ "$FREE" -ge "$NEED" ] || { echo "Нужно ${NEED} ГБ свободного диска, есть ${FREE}"; exit 1; }

[ -d Uni-merge ] || git clone -q https://github.com/inclusionAI/Uni-merge.git
git -C Uni-merge checkout -q 61119d98664782182913c2b5a05869a54dee507e
[ -d venv ] || python3 -m venv venv
. venv/bin/activate
python -c "import torch" 2>/dev/null || pip install -q torch --index-url https://download.pytorch.org/whl/cu124
pip install -q -r Uni-merge/requirements.txt

M="$W/models"
get() { [ -f "$M/$2/.done" ] || { hf download "$1" --local-dir "$M/$2" && touch "$M/$2/.done"; }; }
get Qwen/Qwen3.5-4B base
get occ-ai/OCC-4B occ
get TokenRhythm/NeoHorse-1-4B neo
case "$VARIANTS" in *full*|*codereason*) get empero-ai/Qwen3.8-4B-Distill reason;; esac
case "$VARIANTS" in *full*) get h2oai/h2o-lightning-4b decide;; esac

C="$W/calib"
[ -f "$C/code.jsonl" ] && [ -f "$C/reasoning.jsonl" ] || \
  python Uni-merge/scripts/prepare_calib.py --domains code,reasoning --samples 256 --out "$C"

CODE="--expert occ=$M/occ --dataset occ=$C/code.jsonl --expert neo=$M/neo --dataset neo=$C/code.jsonl"
REAS="--expert reason=$M/reason --dataset reason=$C/reasoning.jsonl"
DEC="--expert decide=$M/decide --dataset decide=$C/reasoning.jsonl"
declare -A V=( [full]="$CODE $REAS $DEC" [code]="$CODE" [codereason]="$CODE $REAS" )

for n in $VARIANTS; do
  args="--baseline cads-flow --base $M/base ${V[$n]} --samples-per-expert 256 --parameter-scope without-vision --gpus $GPU --output $W/out/$n"
  python Uni-merge/scripts/merge.py $args --dry-run
  if [ "$MODE" = run ] && [ ! -f "$W/out/$n/.done" ]; then
    python Uni-merge/scripts/merge.py $args
    touch "$W/out/$n/.done"
  fi
done
[ "$MODE" = run ] || { echo "Проверка пройдена. Для слияния: bash zor-merge.sh run"; exit 0; }

[ -d llama.cpp ] || git clone -q --depth 1 https://github.com/ggml-org/llama.cpp
pip install -q gguf sentencepiece protobuf
[ -x llama.cpp/build/bin/llama-quantize ] || { cmake -S llama.cpp -B llama.cpp/build >/dev/null && cmake --build llama.cpp/build -j --target llama-quantize >/dev/null; }
mkdir -p gguf
for n in $VARIANTS; do
  python llama.cpp/convert_hf_to_gguf.py "out/$n" --outtype f16 --outfile "gguf/$n-f16.gguf"
  llama.cpp/build/bin/llama-quantize "gguf/$n-f16.gguf" "gguf/zor-$n-Q4_K_M.gguf" Q4_K_M
  rm "gguf/$n-f16.gguf"
done
ls -lh gguf
