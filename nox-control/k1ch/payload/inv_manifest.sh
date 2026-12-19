#!/bin/bash
cd /workspace/nox; M=state/inventory_delete_manifest_20261219.tsv; : > $M
CONF="/etc/supervisor/conf.d /workspace/nox/config /workspace/nox/swap /workspace/nox/proxy/config.yaml /workspace/nox/models/ROLES.json"
for d in trained_synergy memory mx spec warm nox-warm-050 nox-warm-ru synergy39 nano_lora legal selected_synergy mind_nano; do
  p=/workspace/nox/models/$d; [ -e $p ] || continue
  sz=$(du -sm $p 2>/dev/null|cut -f1); nf=$(find $p -type f 2>/dev/null|wc -l)
  op=$(lsof +D $p 2>/dev/null | tail -n +2 | awk '{print $1":"$2}' | sort -u | head -3 | tr '\n' ',')
  ref=$(grep -rlF "models/$d" $CONF 2>/dev/null | head -4 | xargs -n1 basename 2>/dev/null | tr '\n' ',')
  echo -e "$d\t${sz}MB\t$nf files\topen=[$op]\tconf_refs=[$ref]" >> $M
done
cut -c1-230 $M; echo "rc=$? sha256(manifest)=$(sha256sum $M|cut -c1-16)"
echo "== top-level"; ls models/memory models/warm models/spec models/mx 2>/dev/null | head -24 | tr '\n' ' '
echo; df -h /workspace|tail -1
