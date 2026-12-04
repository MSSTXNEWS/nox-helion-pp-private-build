#!/bin/bash
# МАНИФЕСТ моделей (канон: ничего не удаляем без sha+манифеста). По умолчанию ТОЛЬКО ЧИТАЕТ.
# Помечает KEEP = модели, которые СЕЙЧАС отданы живым llama-server (-m ...) + тело + файл keep-листа.
# Кандидаты на удаление только ПЕЧАТАЮТСЯ. Удаление отдельно и обратимо: флаг --quarantine переносит кандидатов в models/_to_delete/.
# Жёсткого rm тут НЕТ — его делает владелец вручную после проверки карантина.
set -u
ROOT=/workspace/nox
MDIR=$ROOT/models
STATE=$ROOT/state; mkdir -p "$STATE"
MAN=$STATE/models_manifest.json
KEEPF=$STATE/models_keep.txt           # опциональный список путей/подстрок, которые НЕЛЬЗЯ удалять
LOG=$ROOT/logs/model_manifest.txt
MODE="${1:-report}"                      # report (по умолч.) | --quarantine
exec > >(tee "$LOG") 2>&1
echo "=== МАНИФЕСТ МОДЕЛЕЙ $(date -u +%FT%TZ)  режим=$MODE ==="

# 1) что сейчас в работе: пути из -m у живых llama-server
INUSE=$(ps -eo args 2>/dev/null | grep -oE '\-m[= ]+[^ ]+\.gguf' | sed -E 's/^-m[= ]+//' | sort -u)
echo "-- в работе у llama-server (KEEP, не трогаем) --"; echo "$INUSE" | sed 's/^/  /'

# 2) keep-лист (подстроки), если владелец/агент его создал
KEEPSUB=""; [ -f "$KEEPF" ] && KEEPSUB=$(grep -vE '^\s*#|^\s*$' "$KEEPF")

is_keep(){ # $1=path -> 0 если KEEP
  local p="$1"
  echo "$INUSE" | grep -qxF "$p" && return 0
  case "$p" in */models/body/*) return 0;; esac           # тело всегда KEEP
  [ -n "$KEEPSUB" ] && while IFS= read -r s; do [ -n "$s" ] && case "$p" in *"$s"*) return 0;; esac; done <<< "$KEEPSUB"
  return 1
}

echo
echo "-- инвентарь (путь | ГБ | семья | KEEP?) --"
echo "[" > "$MAN.tmp"; first=1
CAND=(); CANDGB=0; KEEPN=0; TOTGB=0
while IFS= read -r f; do
  [ -z "$f" ] && continue
  sz=$(stat -c%s "$f" 2>/dev/null || echo 0); gb=$(awk "BEGIN{printf \"%.1f\", $sz/1073741824}")
  TOTGB=$(awk "BEGIN{printf \"%.1f\", $TOTGB+$gb}")
  fam=$(echo "$f" | tr 'A-Z' 'a-z' | grep -oE 'qwen|llama|deepseek|mistral|gemma|phi|glm|yi|command-r|qwq|nemotron|tlite|mixtral|falcon' | head -1); [ -z "$fam" ] && fam="?"
  qs=$(head -c 16777216 "$f" 2>/dev/null | sha256sum | cut -c1-16)   # быстрый отпечаток (первые 16МБ)
  if is_keep "$f"; then keep="KEEP"; KEEPN=$((KEEPN+1)); else keep="cand"; CAND+=("$f"); CANDGB=$(awk "BEGIN{printf \"%.1f\", $CANDGB+$gb}"); fi
  printf "  %-7s %6s ГБ  %-10s %s\n" "$keep" "$gb" "$fam" "$f"
  [ $first -eq 0 ] && echo "," >> "$MAN.tmp"; first=0
  printf '{"path":"%s","bytes":%s,"gb":%s,"family":"%s","fp16m":"%s","keep":"%s"}' "$f" "$sz" "$gb" "$fam" "$qs" "$keep" >> "$MAN.tmp"
done < <(find "$MDIR" -type f -name '*.gguf' 2>/dev/null | sort)
echo "]" >> "$MAN.tmp"; mv "$MAN.tmp" "$MAN"

echo
echo "ИТОГО: всего ~${TOTGB} ГБ ; KEEP=$KEEPN ; кандидатов=${#CAND[@]} (~${CANDGB} ГБ освободится)"
echo "манифест: $MAN"
echo
echo "-- КАНДИДАТЫ НА УДАЛЕНИЕ (НЕ в работе) --"
printf '  %s\n' "${CAND[@]:-(нет)}"

if [ "$MODE" = "--quarantine" ]; then
  Q=$MDIR/_to_delete; mkdir -p "$Q"
  echo; echo "-- КАРАНТИН: переношу кандидатов в $Q (обратимо, веса не удалены) --"
  for f in "${CAND[@]:-}"; do [ -z "$f" ] && continue; mv -v "$f" "$Q/" 2>&1 | sed 's/^/  /'; done
  echo "Готово. Проверь список, затем удали вручную: rm -rf $Q"
else
  echo; echo "Это только отчёт. Для переноса лишнего в карантин запусти с флагом --quarantine."
fi
echo "=== КОНЕЦ МАНИФЕСТА ==="
