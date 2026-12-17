#!/usr/bin/env bash
# Слово владельца 18.12: «удали все кроме горячих и теплых весов». Холодные = копии ролей каскада и крупные модели вне каскада.
# Явный список (без wildcard). Перед удалением: не в maps/fd процессов, опись для повторной загрузки.
S=/workspace/nox/models/synergy37; CH=/workspace/nox/channel; exec > $CH/purge_cold.log 2>&1
echo "== $(date -u +%T) purge_cold"
[ -e $CH/OWNER_OK_RECOMPLECT ] || { echo "нет OWNER_OK"; exit 1; }
{ [ -e /run/nox/STOP ] || [ -e /workspace/nox/STOP ]; } && { echo STOP; exit 0; }
LIST="improver_quality deep_advisor_quality fact_research_advisor deep_advisor_dense math_chimera code_quality retrieval_quality deep_advisor improver"
TOMB=$CH/synergy37_deleted_manifest.json; echo "[" > $TOMB; first=1; freed=0
inuse() { grep -l "synergy37/$1/" /proc/[0-9]*/maps 2>/dev/null | head -1; ls -l /proc/[0-9]*/fd 2>/dev/null | grep -q "synergy37/$1/" && echo fd; }
for d in $LIST; do
  [ -d "$S/$d" ] || { echo "нет: $d"; continue; }
  if [ -n "$(inuse $d)" ]; then echo "ОСТАВЛЕНО (открыто процессом): $d"; continue; fi
  sz=$(du -sm "$S/$d" | cut -f1); files=$(find "$S/$d" -type f -printf '%P(%s) ' | head -c 500); rev=$(ls "$S/$d" | tr '\n' ' ')
  [ $first = 1 ] || echo "," >> $TOMB; first=0
  printf '{"dir":"%s","mib":%s,"revision_dirs":"%s","files":"%s","deleted":"%s"}\n' "$d" "$sz" "$rev" "$files" "$(date -u +%FT%TZ)" >> $TOMB
  rm -rf -- "$S/$d" && { echo "удалено: $d ${sz} МиБ"; freed=$((freed+sz)); }
done
echo "]" >> $TOMB
echo "освобождено ≈ $((freed/1024)) ГиБ"; df -h /workspace | tail -1
