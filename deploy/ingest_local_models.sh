#!/bin/bash
# ingest_local_models.sh <папка> [--apply] [--to-disk]: ФОЛБЭК side-load. Основной путь — прямая загрузка с hf-mirror (load_all_models.sh).
# Владелец кладёт файлы модели в папку (подпапка = name из model_map.json, напр. <папка>/qwen3-reranker-0.6b/model.safetensors, либо файл с именем по include модели).
# Скрипт сверяет с картой, считает sha256, кладёт в RAM-дерево (/dev/shm/nox/<имя>) без докачки; источник не трогает. Без --apply = только показать совпадения.
# Затем: bash deploy/load_all_models.sh --warm-only   (CPU-службы + перерегистрация ролей).
R="${NOX_ROOT:-/workspace/nox}"; export NOX_ROOT="$R"; D="${NOX_DEPLOY_DIR:-$(cd "$(dirname "$0")" && pwd)}"; mkdir -p "$R/logs" "$R/state"
[ -n "$1" ] || { echo "usage: $0 <папка> [--apply] [--to-disk]"; exit 0; }
PY="$R/venv/bin/python"; [ -x "$PY" ] || PY=python3
mkdir -p "${NOX_RAMDIR:-/dev/shm/nox}" 2>/dev/null
"$PY" -I "$D/ingest_local_models.py" "$@"; exit 0
