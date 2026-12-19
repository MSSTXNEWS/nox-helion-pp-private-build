#!/bin/bash
N=/workspace/nox; I=$N/models/_k1x_incoming; Q=$N/_to_delete_20261219; L=$N/state/delete_log_20261219.tsv
Q1=unsloth__Qwen3.8-27B-GGUF__Qwen3.8-27B-UD-Q4_K_M.gguf; G1=unsloth__gemma-3-27b-it-qat-GGUF__gemma-3-27b-it-qat-Q4_0.gguf
h(){ a=$(curl -s -m 8 -o /dev/null -w %{http_code} http://127.0.0.1:8200/v1/models); b=$(curl -s -m 8 -o /dev/null -w %{http_code} http://127.0.0.1:8290/v1/models); c=$(curl -s -m 8 -o /dev/null -w %{http_code} http://127.0.0.1:8121/health); echo "$a/$b/$c"; }
log(){ printf "%s\t%s\t%s\tsha16=%s\tdf=%s\thealth=%s\n" "$(date -Is)" "$1" "$2" "$3" "$(df -h $N|tail -1|awk '{print $4}')" "$(h)" >> $L; tail -1 $L; }
{ [ -e $N/channel/STOP ]; } && { echo STOP; exit 0; }
echo "pre health $(h) df=$(df -h $N|tail -1|awk '{print $4}')"
echo "== refs (live)"; grep -rnE "Qwen3\.8|gemma-3-27b" /etc/supervisor/conf.d/*.conf $N/swap/*.yaml $N/config/*.yaml 2>/dev/null | grep -vE "\.bak|pre_|bak_" | cut -c1-200 | head -12
echo "== other Qwen3.8/gemma files on K1"; find $N/models -maxdepth 4 \( -iname "*qwen3.8*" -o -iname "*gemma*" \) -not -path "*/_k1x_incoming/*" 2>/dev/null | head -8
mkdir -p $Q/k1x_cand
for f in "$Q1:1bce504dfecd8415" "$G1:b405de6d8a75a177"; do n=${f%%:*}; s=${f##*:}; p=$I/$n
  [ -f $p ] || { echo "absent $n"; continue; }
  [ -z "$(timeout 20 lsof $p 2>/dev/null)" ] || { echo "OPEN $n skip"; continue; }
  sz=$(du -m $p|cut -f1); mv $p $Q/k1x_cand/$n; log "mv->quarantine $n" "${sz}MB" $s
  if [ "$(h)" = "200/200/200" ]; then rm -f $Q/k1x_cand/$n; log "rm $n" "${sz}MB" $s; else mv $Q/k1x_cand/$n $p; log ROLLBACK $n; fi
done
ls -la $I | awk '{print $5,$9}' | head -12
