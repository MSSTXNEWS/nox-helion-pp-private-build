#!/bin/bash
# Запускаем llama-server НАПРЯМУЮ с моделью советника -> видим настоящую причину "upstream command exited prematurely".
cd /workspace/nox 2>/dev/null || exit 1
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)

echo "== VRAM сейчас (сколько свободно рядом с телом) =="
nvidia-smi --query-gpu=memory.total,memory.used,memory.free --format=csv,noheader 2>/dev/null

echo "== файлы советников (размер, не битые/не частичные?) =="
for d in subcores/qwen3-30b-a3b-instruct big/council/huihui-opus-35b warm/qwq-32b; do
  ls -lh models/$d/*.gguf 2>/dev/null | awk '{print "  "$5"  "$9}' || echo "  нет $d"
done

echo "== llama-server версия/сборка =="
$BIN --version 2>&1 | head -4

echo "== ПРЯМОЙ запуск A3B советника (лёгкий: 3B активных) на :8137, ловим краш (40с) =="
M=$(ls -S models/subcores/qwen3-30b-a3b-instruct/*.gguf 2>/dev/null | head -1)
echo "MODEL: $M"
if [ -n "$M" ]; then
  timeout 45 "$BIN" -m "$M" --host 127.0.0.1 --port 8137 -c 4096 -ngl 999 --no-mmap 2>&1 | head -45
  echo "---(если сервер поднялся и слушает — краша нет; если выпал стек/ошибка выше — вот причина)---"
fi
pkill -f 'port 8137' 2>/dev/null; fuser -k 8137/tcp 2>/dev/null
echo "RUN_ADVISOR_DONE"
