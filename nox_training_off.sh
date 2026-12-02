#!/usr/bin/env bash
# Выключить обучение весов ПОЛНОСТЬЮ (пока), освободить VRAM под Совет. Чат/рисование/ядро не трогаем.
set -u
N=/workspace/nox
sup=$(command -v supervisorctl || echo supervisorctl)
echo "=== VRAM ДО ==="; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader 2>/dev/null
echo "=== сервисы обучения ==="
$sup status 2>/dev/null | grep -iE 'train|autotrain|distill|learn|weight|teach|lora' || echo "(не найдено через supervisorctl)"
echo "=== останавливаю обучение ==="
for p in $($sup status 2>/dev/null | grep -iE 'train|autotrain|distill|learn|weight|teach|lora' | awk '{print $1}'); do echo "stop $p"; $sup stop "$p"; done
pkill -f autotrain 2>/dev/null && echo "autotrain остановлен"
pkill -f 'distill' 2>/dev/null
# флаг + фаза (по канону: обучение уступает)
mkdir -p "$N/state"; echo idle > "$N/state/gpu_phase" 2>/dev/null; touch "$N/state/train.off" 2>/dev/null
sleep 5
echo "=== VRAM ПОСЛЕ ==="; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader 2>/dev/null
echo "=== кто сейчас на GPU ==="; nvidia-smi --query-compute-apps=pid,used_memory,process_name --format=csv,noheader 2>/dev/null | head -20
echo "Обучение выключено. Пришли вывод Claude — по свободной VRAM подниму Совет (advisor_serve, без OOM)."
