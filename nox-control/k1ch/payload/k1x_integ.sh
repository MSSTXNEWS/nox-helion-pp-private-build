#!/bin/bash
# интеграция скачанного: npm tgz -> webserve/vendor/<pkg>@<ver>/ + SHA256SUMS; затем пересверка каталога
N=/workspace/nox; V=$N/webserve/vendor; P=$N/state/lanes_repo/nox-control/k1ch/payload; S=$N/state/k1x_dl
[ -d $V ] || { echo "no $V"; exit 1; }
df -BG $N | tail -1 | awk '{print "free",$4}'
n=0; skip=0; fail=0
for f in $N/pkg_web/*.tgz; do b=$(basename $f .tgz); d=$V/$(echo "$b" | sed -E 's/-([0-9][^-]*(-[A-Za-z0-9.]+)?)$/@\1/')
  if [ -d "$d" ]; then skip=$((skip+1)); continue; fi
  t=$(mktemp -d); if tar xzf $f -C $t 2>/dev/null && [ -d $t/package ]; then mkdir -p $d && cp -a $t/package/. $d/ && (cd $d && find . -type f ! -name SHA256SUMS -print0 | xargs -0 sha256sum > SHA256SUMS) && n=$((n+1)); else fail=$((fail+1)); fi; rm -rf $t; done
echo "extracted=$n already=$skip fail=$fail vendor_dirs=$(ls $V | wc -l) vendor_size=$(du -sm $V | cut -f1)MB"
echo "tgz sha256 manifest: $(sha256sum $N/pkg_web/*.tgz | sha256sum | cut -c1-16)"
for p in 8081; do echo "web :$p $(curl -s -m 5 -o /dev/null -w %{http_code} http://127.0.0.1:$p/)"; done
nice -n 19 python3 -I $P/k1x_audit.py 2>&1 | head -2
C=/etc/supervisor/conf.d/nox_drive_channel.conf; R=$(grep -o 'NOXCH_REMOTE="[^"]*"' $C | head -1 | cut -d'"' -f2); G=$(grep -o 'RCLONE_CONFIG="[^"]*"' $C | head -1 | cut -d'"' -f2)
RCLONE_CONFIG=$G rclone copyto $N/state/k1x_audit/audit_300.csv "${R}OUT/k1x_audit_300_after2.csv" 2>/dev/null && echo uploaded
cat $S/dl4_done 2>/dev/null; cat $S/hf2_receipts.tsv | cut -c1-120
