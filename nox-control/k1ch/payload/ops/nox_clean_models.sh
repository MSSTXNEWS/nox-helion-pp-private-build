#!/usr/bin/env bash
# Чистка весов NOX. Без аргумента — только показывает. С --apply удаляет БЕЗВОЗВРАТНО ровно этот список.
# Всё из списка — публичные модели из интернета, их можно скачать заново. Горячие и тёплые веса каскада не трогаются.
set -u
M=/workspace/nox/models; L=/workspace/nox/backups; mkdir -p "$L"
LIST=(
 "judge/skywork-reward-v2-8b"
 "ready_20261219/SWivid__F5-TTS"
 "ready_20261219/coqui__XTTS-v2"
 "ready_20261219/ai-forever__sbert_large_nlu_ru"
 "ready_20261219/jinaai__jina-embeddings-v3"
 "ready_20261219/Qwen__Qwen3-VL-Embedding-2B"
 "mx/chatterbox"
 "voice/parakeet-tdt-0.6b-v3/parakeet-tdt-0.6b-v3.nemo"
 "voice/whisper-large-v3-turbo"
)
USED=$( { cat /proc/[0-9]*/maps 2>/dev/null | awk '{print $6}'; ls -l /proc/[0-9]*/fd 2>/dev/null | awk '{print $NF}'; } | grep -F "$M/" | sort -u )
total=0; LOG="$L/clean-$(date +%Y%m%d-%H%M%S).txt"
for r in "${LIST[@]}"; do
  p="$M/$r"
  [ -e "$p" ] || { echo "нет:      $r"; continue; }
  [ -L "$p" ] && { echo "ссылка, пропуск: $r"; continue; }
  if printf '%s\n' "$USED" | grep -qF "$p"; then echo "ЗАНЯТ, пропуск: $r"; continue; fi
  k=$(du -sk "$p" | cut -f1); total=$((total+k)); printf '%6.1f ГБ  %s\n' "$(echo "$k" | awk '{print $1/1048576}')" "$r"
  if [ "${1:-}" = "--apply" ]; then echo "$r $k KiB" >> "$LOG"; rm -rf -- "$p" && echo "   удалено"; fi
done
awk -v k=$total 'BEGIN{printf "ИТОГО: %.1f ГБ\n", k/1048576}'
[ "${1:-}" = "--apply" ] && echo "журнал: $LOG" || echo "Это был просмотр. Удалить: bash $0 --apply"
df -BG /workspace | tail -1
