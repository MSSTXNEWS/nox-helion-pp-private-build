#!/bin/bash
# «Живой контур», идемпотентный принт-патч. Пишет ТОЛЬКО в /workspace/nox/staging/{live_loop,canon}.
set -u
export PYTHONDONTWRITEBYTECODE=1
S="$(cd "$(dirname "$0")" && pwd)/live_loop"; ST=/workspace/nox/staging; H=$ST/live_loop
mkdir -p "$H" "$ST/canon" "$H/receipts" || exit 1
rc=0
echo "== install"
for f in body_state.py wcp.py e2e_live.py propose_core_health.py; do
  if cmp -s "$S/$f" "$H/$f"; then echo "same $f"; else cp "$S/$f" "$H/$f" && echo "wrote $f" || rc=1; fi
done
echo "== canon"
T=$(mktemp); gzip -dc "$S/NOX_CANON_CORE_v10_1.md.gz" > "$T" || rc=1
C=$ST/canon/NOX_CANON_CORE_v10_1.md
if [ ! -e "$C" ]; then cp "$T" "$C" && chmod 644 "$C" && echo "wrote $C"; elif cmp -s "$T" "$C"; then echo "same $C"; else echo "DIFFERS, not overwritten: $C"; rc=1; fi
rm -f "$T"; sha256sum "$C"
cat > "$H/PROPOSAL_cron_e2e.txt" <<'C'
# Предложение лидеру, НЕ установлено. /etc/cron.d/nox_live_e2e :
23 5 * * * root /usr/bin/python3 -I -B /workspace/nox/staging/live_loop/body_state.py >/dev/null && /usr/bin/python3 -I -B /workspace/nox/staging/live_loop/e2e_live.py >/dev/null
C
run(){ echo "== $1"; timeout "$2" nice -n 10 python3 -I -B "$H/$1" "${@:3}" 2>&1 | tee "$H/receipts/last_${1%.py}.json"; [ "${PIPESTATUS[0]}" = 0 ] || rc=1; }
run body_state.py 30
run wcp.py 20 "цели обещания сроки владельца"
run propose_core_health.py 30
run e2e_live.py 130
echo "== files"; (cd "$H" && find . -type f | sort | head -30)
(cd "$H" && sha256sum *.py body_state.json)
echo "rc=$rc"; exit $rc
