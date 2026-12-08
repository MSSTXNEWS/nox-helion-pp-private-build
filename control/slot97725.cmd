#!/usr/bin/env bash
# NOX K1: V25 durable OnePrint, source-pinned, single incumbent owner.
# The legacy poller pre-ACK is NOT proof that this script executed.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_v25_oneprint_k1.py
BLOB=efec6abe9888328fee86753dff1911cce0634cce
hold(){ printf 'HOLD_NOX_V25_%s\n' "$1"; exit 75; }
[[ "$EUID" -eq 0 ]] || hold ROOT
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || hold K1_DIRECTORY
done
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || hold BRANCH
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || hold SOURCE
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$BLOB" ]] || hold SOURCE_GIT_BLOB
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$BLOB" ]] || hold WORKTREE_BLOB

timeout -k 5s 30s python3 -I -B "$REPO/$REL" --selftest || hold SELFTEST
set +e
timeout -k 10s 820s python3 -I -B "$REPO/$REL" --apply
apply_rc=$?
set -e
printf 'NOX_V25_APPLY_RC=%s\n' "$apply_rc"
printf 'NOX_V25_NATIVE_REPORT=%s\n' "$ROOT/control_reports/NOX_V25_ONEPRINT_NATIVE.json"
set +e
timeout -k 5s 25s python3 -I -B "$REPO/$REL" --audit \
  > "$ROOT/control_reports/NOX_V25_POST_APPLY_AUDIT.json"
audit_rc=$?
set -e
printf 'NOX_V25_AUDIT_RC=%s\n' "$audit_rc"
if [[ -f "$ROOT/control_reports/NOX_V25_ONEPRINT_NATIVE.json" ]]; then
  python3 -I -B - "$ROOT/control_reports/NOX_V25_ONEPRINT_NATIVE.json" <<'PY'
import json,sys
try:
    x=json.load(open(sys.argv[1]))
    p=x.get('native_probe') or {}
    print('NOX_V25_K1_RECEIPT_STATUS='+str(x.get('status','UNKNOWN')))
    print('NOX_V25_NATIVE_15_PIDS='+str(p.get('physical_15_pids','UNKNOWN')))
    print('NOX_V25_RECEIPT_DELIVERY='+str((x.get('final_delivery') or {}).get('state','UNKNOWN')))
except Exception as e:
    print('HOLD_NOX_V25_RECEIPT_UNREADABLE_'+type(e).__name__)
PY
fi
# Source CI, published slot, and PID count are NOT COMBANK/S03 or full restart.
echo 'FULL_HOST_RESTART_HOLD_UNTIL_OWNER_CURSOR_STOP_AND_RESTORE_ATTESTED'
exit "$apply_rc"
