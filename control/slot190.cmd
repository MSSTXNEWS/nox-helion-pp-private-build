#!/bin/bash
# slotNNN — ТОЧЕЧНОЕ удаление ТОЛЬКО gpt-oss-120b (владелец разрешил явно). Манифест+sha, проверка не-занят. НИЧЕГО массового.
echo "=== DROP gpt-oss-120b $(date -u +%FT%TZ) ==="
M=/workspace/nox/models
D=$(find "$M" -maxdepth 3 -iname '*gpt*oss*120b*' 2>/dev/null | head -1)
echo "цель: $D"
if [ -z "$D" ] || [ ! -e "$D" ]; then echo "НЕ НАЙДЕНО — выходим"; exit 0; fi
CNT=$(find "$M" -maxdepth 3 -iname '*gpt*oss*120b*' 2>/dev/null | wc -l)
SZB=$(du -sb "$D" 2>/dev/null | cut -f1); SZG=$(( ${SZB:-0} / 1073741824 ))
echo "совпадений: $CNT  размер: ${SZG} ГБ"
[ "$CNT" = "1" ] || { echo "не ровно одно совпадение — СТОП"; exit 1; }
[ "${SZG:-0}" -ge 40 ] || { echo "размер <40 ГБ, не похоже на 120b — СТОП"; exit 1; }
H=$(lsof +D "$D" 2>/dev/null | tail -n +2 | wc -l)
echo "держателей файлов (lsof): $H"
[ "${H:-1}" = "0" ] || { echo "ФАЙЛЫ ЗАНЯТЫ — СТОП (сначала выгрузи модель)"; exit 1; }
MAN=/workspace/nox/state/manual_delete_manifest.tsv
SHA=$(find "$D" -type f -printf '%s %p\n' 2>/dev/null | sha256sum | cut -d' ' -f1)
printf '%s\tDROP\t%s\t%s\tlisting_sha=%s\n' "$(date -u +%FT%TZ)" "$D" "$SZB" "$SHA" >> "$MAN"
echo "манифест: $MAN  sha=$SHA"
rm -rf "$D" && echo "УДАЛЕНО: $D"
echo "--- диск после ---"; df -h /workspace | tail -1
echo "=== END DROP ==="
