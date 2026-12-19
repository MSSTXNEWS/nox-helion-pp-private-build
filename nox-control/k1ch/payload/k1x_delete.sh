#!/bin/bash
N=/workspace/nox; Q=$N/_to_delete_20261219; L=$N/state/delete_log_20261219.tsv
h(){ a=$(curl -s -m 8 -o /dev/null -w %{http_code} http://127.0.0.1:8200/v1/models); b=$(curl -s -m 8 -o /dev/null -w %{http_code} http://127.0.0.1:8290/v1/models); c=$(curl -s -m 8 -o /dev/null -w %{http_code} http://127.0.0.1:8121/health); echo "$a/$b/$c"; }
log(){ printf "%s\t%s\t%s\tdf=%s\thealth8200/8290/8121=%s\n" "$(date -Is)" "$1" "$2" "$(df -h $N|tail -1|awk '{print $4}')" "$(h)" >> $L; tail -1 $L; }
echo "pre health $(h)"; [ "$(h)" = "200/200/200" ] || { echo ABORT_unhealthy; exit 1; }
echo "image-guard refs:"; grep -rln "image-guard-20261215\|models/warm" /etc/supervisor/conf.d/*.conf $N/swap/*.yaml $N/organs $N/ops $N/web 2>/dev/null | grep -v "\.bak" | head -8
for d in nox-warm-ru synergy39; do
  if [ -d $Q/$d ] && [ -z "$(timeout 20 lsof +D $Q/$d 2>/dev/null)" ]; then sz=$(du -sh $Q/$d|cut -f1); rm -rf $Q/$d; log "rm $Q/$d" "$sz"; fi
done
# nano_lora: refs check
r=$(grep -ln "nano_lora" /etc/supervisor/conf.d/*.conf $N/swap/*.yaml 2>/dev/null | grep -v "\.bak\|pre_")
if [ -z "$r" ] && [ -z "$(timeout 20 lsof +D $N/models/nano_lora 2>/dev/null)" ]; then
  sz=$(du -sh $N/models/nano_lora|cut -f1); mv $N/models/nano_lora $Q/nano_lora; log "mv nano_lora->quarantine" "$sz"; sleep 20
  if [ "$(h)" = "200/200/200" ]; then rm -rf $Q/nano_lora; log "rm nano_lora" "$sz"; else mv $Q/nano_lora $N/models/nano_lora; log ROLLBACK nano_lora; fi
else echo "nano_lora referenced: $r"; fi
log "keep trained_synergy (live BODY Inkling gguf in nox_cascade_draft_recovery, lsof open)" 17G
log "keep models/warm (image-guard nsfw/age classifiers = moderation)" 655M
ls $Q
