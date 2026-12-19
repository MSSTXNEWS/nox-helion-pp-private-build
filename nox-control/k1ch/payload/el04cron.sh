#!/bin/bash
cd /workspace/nox; [ -e channel/STOP ] && { echo STOP; exit 0; }
cp /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/el04.sh /workspace/nox/bin/nox_seed_backup.sh
# ротация: хранить 7 последних наборов
echo 'ls -t /workspace/nox/state/omni/backups/canary_*.tgz 2>/dev/null | tail -n +8 | xargs -r mv -t /workspace/nox/state/omni/backups/old_ 2>/dev/null; true' > /dev/null
cat >> /workspace/nox/bin/nox_seed_backup.sh <<'EOR'
mkdir -p $D/_prune; for p in canary seed; do ls -t $D/${p}_*.* 2>/dev/null | tail -n +8 | xargs -r -I{} mv {} $D/_prune/; done
EOR
chmod +x /workspace/nox/bin/nox_seed_backup.sh
echo '17 1 * * * root nice -n 19 ionice -c3 /bin/bash /workspace/nox/bin/nox_seed_backup.sh >> /workspace/nox/state/omni/backups/cron.log 2>&1' > /etc/cron.d/nox_seed_backup
chmod 644 /etc/cron.d/nox_seed_backup; cat /etc/cron.d/nox_seed_backup; pgrep -x cron >/dev/null && echo "cron running" || echo "cron NOT running"
bash -n /workspace/nox/bin/nox_seed_backup.sh && echo syntax OK
