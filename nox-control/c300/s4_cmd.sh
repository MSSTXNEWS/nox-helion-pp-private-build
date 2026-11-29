echo "K1: s4_cmd"
for p in $(pgrep -f "llama-server.*--port (8104|8141)"); do echo "== $(ps -o args= -p $p | sed -E 's#/workspace/nox/[^ ]*/##g' | cut -c1-700)"; done
B=$(ps -o args= -p $(pgrep -f "llama-server.*--port 8104" | head -1) | awk '{print $1}'); echo "bin=$B"
$B --help 2>&1 | grep -iE "^ *(-md|--model-draft|--spec|--draft|--cache-reuse|--slot-save|--ctx-checkpoints|--swa|--lookup|--ngram)" | cut -c1-140 | head -20
ls -la /workspace/nox/models 2>/dev/null | grep -iE "qwen3-(0|1)\.?[0-9]*b|draft" | head
find /workspace -maxdepth 4 -iname "*Qwen3-*0.6B*gguf" -o -maxdepth 4 -iname "*Qwen3-*1.7B*gguf" 2>/dev/null | head
cat /workspace/nox/state/body_*cmd* 2>/dev/null | head -c 800
echo END
