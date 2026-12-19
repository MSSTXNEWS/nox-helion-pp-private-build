#!/bin/bash
# Карантин холодных весов (mv в _to_delete на той же ФС), без rm. Откат: mv обратно.
set -u
Q=/workspace/nox/_to_delete_20261219; mkdir -p $Q; LOG=$Q/MOVED.tsv
NAMES="trained_synergy warm nox-warm-ru synergy39 nano_lora"
# живые конфиги: supervisor + llama-swap (без .bak/.pre_*)
LIVE=$(ls /etc/supervisor/conf.d/*.conf 2>/dev/null; ls /workspace/nox/swap/*.yaml /workspace/nox/swap/*.yml 2>/dev/null | grep -v -E 'bak|pre_')
for n in $NAMES; do
  m=$(find /workspace -maxdepth 4 -type d -name "$n" -not -path "*/_to_delete_*" -not -path "*/.git/*" 2>/dev/null)
  c=$(echo "$m" | grep -c .)
  if [ "$c" != "1" ]; then echo "SKIP $n matches=$c [$m]"; continue; fi
  if lsof +D "$m" 2>/dev/null | grep -q .; then echo "SKIP $n open"; continue; fi
  if [ -n "$LIVE" ] && grep -l -F "$n" $LIVE 2>/dev/null | grep -q .; then echo "SKIP $n live-conf-ref: $(grep -l -F "$n" $LIVE | tr '\n' ' ')"; continue; fi
  sz=$(du -sm "$m" | cut -f1)
  mv "$m" "$Q/$n" && echo -e "$n\t$m\t${sz}MB\t$(date -u +%FT%TZ)" >> $LOG && echo "MOVED $n $sz MB from $m"
  for p in 8200 8290 8121; do printf "port $p: "; curl -s -o /dev/null -m 5 -w "%{http_code}\n" http://127.0.0.1:$p/ ; done
done
echo "== quarantine"; du -sm $Q; df -h /workspace | tail -1
