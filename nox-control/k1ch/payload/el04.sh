#!/bin/bash
cd /workspace/nox; [ -e channel/STOP ] && { echo STOP; exit 0; }
D=state/omni/backups; mkdir -p $D; T=$(date -u +%Y%m%d_%H%M)
echo "ssd_free_gib=$(df -BG --output=avail /workspace | tail -1 | tr -dc 0-9)"
echo "soul size: $(du -sm soul_memfs 2>/dev/null | cut -f1) MB"
if [ -d soul_memfs/.git ]; then git -C soul_memfs bundle create ../$D/seed_$T.bundle --all 2>&1 | tail -1; else tar czf $D/seed_$T.tgz -C soul_memfs . 2>&1|tail -1; fi
tar czf $D/canary_$T.tgz -C / etc/supervisor/conf.d workspace/nox/config workspace/nox/proxy/config.yaml workspace/nox/swap 2>&1 | tail -1
for f in $D/*_$T.*; do echo "$(sha256sum $f | cut -c1-16) $(du -k $f | cut -f1)KB $f"; done
for f in $D/seed_$T.bundle; do [ -f $f ] && git bundle verify $f 2>&1 | tail -1; done
for f in $D/canary_$T.tgz; do tar tzf $f >/dev/null && echo "canary tar OK"; done
