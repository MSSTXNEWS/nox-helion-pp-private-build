#!/bin/bash
# NOX v9.1 install: канон + fetch_integrate + служба 24/7 (staging only, без рестартов, без kill, автозапуск при перезагрузке K1 выключен)
set -u
ROOT=${NOX_ROOT:-/workspace/nox}; ST=$ROOT/staging; P=${P:-$(dirname "$(readlink -f "$0")")}; D=$ST/selfloop
TS=$(date -u +%Y%m%dT%H%M%SZ); mkdir -p $ST/receipts $ST/canon $D
fail(){ echo "{\"kind\":\"v91_install\",\"status\":\"FAIL\",\"reason\":\"$1\",\"ts\":\"$TS\"}" > $ST/receipts/V91-$TS.json; echo "FAIL: $1"; exit 1; }
for s in $ROOT/state/STOP $ST/STOP; do [ -e "$s" ] && fail "STOP:$s"; done
FREE=$(df -BG --output=avail $ROOT | tail -1 | tr -dc 0-9); [ "${FREE:-0}" -lt 23 ] && fail "ssd_reserve free=${FREE}G<23G"
for f in fetch_integrate.py gpu_governor.py selfloop.py; do python3 -I -m py_compile $P/$f || fail "py_compile:$f"; done
cp $P/fetch_integrate.py $P/gen_ant_needs.py $D/ && cp $P/ant_review_[ABC].md $ST/canon/ 2>/dev/null; NOX_ROOT=$ROOT python3 -I $D/gen_ant_needs.py; cp $P/canon91.md $P/canon91_archive.md $ST/canon/ || fail "copy"
( cd $ST/canon && sha256sum canon91.md canon91_archive.md > SHA256SUMS )
if pgrep -f 'fetch_integrate.py --loop' >/dev/null; then SVC=already_running; else
  ( cd $D && FI_MAX_REPO_MB=250 NOX_ROOT=$ROOT exec nohup nice -n 19 python3 fetch_integrate.py --loop > $D/fi.log 2>&1 < /dev/null ) > /dev/null 2>&1 < /dev/null &
  sleep 3
  pgrep -f 'fetch_integrate.py --loop' >/dev/null && SVC=started || SVC=not_started; fi
echo "{\"kind\":\"v91_install\",\"status\":\"PASS\",\"service\":\"$SVC\",\"ssd_free_gib\":$FREE,\"canon_sha\":\"$(sha256sum $ST/canon/canon91.md | cut -c1-16)\",\"ts\":\"$TS\"}" > $ST/receipts/V91-$TS.json
cat $ST/receipts/V91-$TS.json; echo; echo "rollback: python3 $D/fetch_integrate.py --rollback ИМЯ ; остановка службы — командой владельца (pkill -f fetch_integrate)"
