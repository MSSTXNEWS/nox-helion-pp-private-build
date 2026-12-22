#!/bin/bash
# V92: selfloop 3.2 (самопереезд без kill) + tuner + sysbus + fetch_integrate + срез сервера. Только staging, live-дерево не трогает.
ROOT=/workspace/nox; ST=$ROOT/staging; P=$(dirname "$(readlink -f "$0")")
for b in $ROOT/state/STOP $ST/STOP $ROOT/channel/STOP; do [ -e "$b" ] && { echo "HOLD: STOP beacon $b"; exit 3; }; done
FREE=$(df -PB1 $ROOT | awk 'NR==2{print int($4/1073741824)}'); [ "$FREE" -ge 23 ] || { echo "HOLD: ssd_free=${FREE}GiB<23"; exit 3; }
for f in selfloop.py nox_tuner.py fetch_integrate.py nox_sysbus.py gpu_governor.py gen_ant_needs.py server_snapshot.py; do python3 -m py_compile $P/$f || { echo "FAIL compile $f"; exit 1; }; done
mkdir -p $ST/selfloop $ST/canon $ST/reports $ST/receipts
cp $ST/selfloop/selfloop.py $ST/selfloop/selfloop.py.bak_v31 2>/dev/null
for f in selfloop.py nox_tuner.py fetch_integrate.py nox_sysbus.py gpu_governor.py gen_ant_needs.py server_snapshot.py; do cp $P/$f $ST/selfloop/$f; done
cp $P/canon91.md $P/canon91_archive.md $P/ant_review_*.md $ST/canon/ 2>/dev/null; (cd $ST/canon && sha256sum *.md > SHA256SUMS)
(cd $ST/selfloop && python3 gen_ant_needs.py 2>&1 | tail -2)
chk(){ pgrep -f "$1" >/dev/null && echo "$1: running" || echo "$1: NOT running"; }
for s in nox_tuner.py nox_sysbus.py fetch_integrate.py gpu_governor.py; do chk "$s"; done
pgrep -af "selfloop.py --loop" | head -2
echo "selfloop on disk: $(grep -m1 '^VERSION' $ST/selfloop/selfloop.py)"
echo "{\"kind\":\"v92_install\",\"ts\":\"$(date -u +%Y%m%dT%H%M%SZ)\",\"status\":\"PASS\",\"note\":\"files copied to staging; running selfloop process keeps old in-memory code until restarted\"}" > $ST/receipts/V92-$(date -u +%Y%m%dT%H%M%S).json
python3 $P/server_snapshot.py | head -c 7500
