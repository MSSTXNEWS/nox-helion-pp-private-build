#!/bin/bash
N=/workspace/nox; A=$N/state/audit_live; mkdir -p $A
nohup nice -n 19 ionice -c3 bash -c '
N='$N'; A='$A'
find $N/models -maxdepth 5 -type f \( -iname "*Inkling-2-Mini-Prime*.gguf" -o -iname "*mmproj*Q8*.gguf" -o -iname "T-pro-it-2.1-Q5_K_M.gguf" -o -iname "*Nemotron-Cascade-2-30B-A3B-Q4_K_M.gguf" -o -iname "*Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf" -o -iname "T-Search-Q5_K_M.gguf" -o -iname "Flint-v1.1-Q4_K_M.gguf" -o -iname "Hy-MT3-7B-Q8_0.gguf" \) 2>/dev/null > $A/files.txt
: > $A/sha_cache.tsv
while read f; do s=$(sha256sum "$f" | cut -c1-64); printf "%s\t%s\t%s\n" "$f" "$(stat -c %s "$f")" "$s" >> $A/sha_cache.tsv; done < $A/files.txt
echo done > $A/sha_done
' > $A/sha.log 2>&1 &
echo started; sleep 3; cat $A/files.txt 2>/dev/null | head -20
