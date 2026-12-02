#!/usr/bin/env bash
# NOX: освободить регенерируемое место + доустановить Совет.
# БЕЛЫЙ СПИСОК (НЕ трогаем): рисование (flux/draw_detail/invoke/comfy), тёплые веса (warm), ядро (student/body/gpu).
set -u
N=/workspace/nox
TS=$(date +%s)
manifest="$N/state/progress/freed_manifest_$TS.txt"; : > "$manifest"
echo "== ДИСК ДО ==" ; df -h "$N" | tail -1

safe_rm(){  # path reason  — пишет sha в манифест, потом удаляет
  local p="$1" why="$2"
  [ -e "$p" ] || { echo "[нет] $p"; return 0; }
  local sz; sz=$(du -sh "$p" 2>/dev/null | awk '{print $1}')
  echo "[освобождаю] $p ($sz) — $why"
  { echo "### $p ($sz) — $why"; find "$p" -type f -print0 2>/dev/null | xargs -0 -r sha256sum 2>/dev/null; } >> "$manifest"
  rm -rf "$p"
}

# Регенерируемое / промежуточное / непринятое:
safe_rm "$N/models/music"             "сгенерированная музыка (пересоздаётся)"
safe_rm "$N/distill_v2"               "промежуточные данные дистилляции (обучение на паузе)"
safe_rm "$N/models/adapter_candidates" "непринятые кандидаты адаптеров"

echo "== ДИСК ПОСЛЕ очистки ==" ; df -h "$N" | tail -1
echo "sha-манифест удалённого: $manifest"

# Инвентарь крупных (НЕ трогаю — только показать, чтобы спланировать gpt-oss-120b):
echo "== КРУПНЫЕ КАНДИДАТЫ (для 120b, только показ) =="
for d in gpu agents student emotion nano_lora stewards; do
  echo "-- models/$d --"; du -sh "$N/models/$d"/* 2>/dev/null | sort -rh | head -6
done

echo "== ДОУСТАНОВКА Совета =="
bash "$N/ops/nox_council_setup.sh"
