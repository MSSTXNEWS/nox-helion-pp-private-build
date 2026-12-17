#!/usr/bin/env bash
# Слово владельца 18.12: «удали все кроме горячих и теплых весов». HOT/WARM = роли каскада (переносятся в cascade17) + всё, на что есть ссылка в конфигах/процессах.
# Остальное в synergy37 удаляется по одной папке (без wildcard), предварительно пишется опись для повторной загрузки.
set -u
M=/workspace/nox/models; S=$M/synergy37; C=$M/cascade17; CH=/workspace/nox/channel; N=/workspace/nox
OUT=$CH/purge_synergy37.log; exec > >(tee -a $OUT) 2>&1
echo "== $(date -u +%T) purge_synergy37"
[ -e $CH/OWNER_OK_RECOMPLECT ] || { echo "нет OWNER_OK — выход"; exit 1; }
[ -e /run/nox/STOP ] || [ -e $N/STOP ] && { echo "STOP — выход"; exit 0; }
# 1) перенос нужных файлов каскада (rename на той же ФС), заменяя ссылки
mvrole() { # src_glob dst
  local src; src=$(ls $1 2>/dev/null | head -1); [ -f "$src" ] || { echo "нет $1"; return; }
  if [ -L "$2" ]; then mv -f "$src" "$2" && echo "перенесено: $(basename $2) <- $src"; else echo "оставлено как есть (не ссылка): $2"; fi
}
mvrole "$S/retrieval_quality/*/T-Search-Q5_K_M.gguf" $C/SEARCH/T-Search-Q5_K_M.gguf
mvrole "$S/code_quality/*/Flint-v1.1-Q4_K_M.gguf"    $C/EXTRA/Flint-v1.1-Q4_K_M.gguf
mvrole "$S/improver_quality/*/T-pro-it-2.1-Q5_K_M.gguf" $C/S0_S1_S2/T-pro-it-2.1-Q5_K_M.gguf
find $C -xtype l -print | sed 's/^/БИТАЯ ССЫЛКА: /'
# 2) ссылки на папки synergy37 в конфигах, службах, процессах
REFS=$CH/synergy37_refs.txt; : > $REFS
for p in $(ls /proc | grep -E '^[0-9]+$'); do tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null; echo; tr '\0' '\n' < /proc/$p/environ 2>/dev/null; done 2>/dev/null | grep -o 'synergy37/[A-Za-z0-9_.-]*' | sort -u >> $REFS
timeout 150 grep -rIoh --include='*.py' --include='*.json' --include='*.yaml' --include='*.yml' --include='*.conf' --include='*.sh' --include='*.toml' --include='*.env' \
  --exclude-dir=models --exclude-dir=.git --exclude-dir=channel --exclude-dir=node_modules --exclude-dir=_backup -e 'synergy37/[A-Za-z0-9_.-]*' $N /etc/supervisor* 2>/dev/null | sort -u >> $REFS
sort -u -o $REFS $REFS; echo "ссылки на synergy37/*: $(wc -l < $REFS)"; cat $REFS | head -40
# 3) опись + удаление по одной папке
TOMB=$CH/synergy37_deleted_manifest.json; echo "[" > $TOMB; first=1; freed=0
for d in $(ls $S); do
  [ -d "$S/$d" ] || continue
  if grep -q "synergy37/$d\$" $REFS; then echo "ОСТАВЛЕНО (ссылка): $d"; continue; fi
  if lsof +D "$S/$d" >/dev/null 2>&1 && [ -n "$(lsof +D "$S/$d" 2>/dev/null)" ]; then echo "ОСТАВЛЕНО (открыто процессом): $d"; continue; fi
  sz=$(du -sm "$S/$d" | cut -f1); files=$(find "$S/$d" -type f -printf '%P ' | head -c 400)
  rev=$(ls "$S/$d" | head -3 | tr '\n' ' ')
  [ $first = 1 ] || echo "," >> $TOMB; first=0
  printf '{"dir":"%s","mib":%s,"rev_dirs":"%s","files":"%s","deleted":"%s"}' "$d" "$sz" "$rev" "$files" "$(date -u +%FT%TZ)" >> $TOMB
  rm -rf -- "$S/$d" && { echo "удалено: $d ${sz} МиБ"; freed=$((freed+sz)); }
done
echo "]" >> $TOMB
echo "освобождено ≈ $((freed/1024)) ГиБ"; ls $S | head -40; df -h /workspace | tail -1
