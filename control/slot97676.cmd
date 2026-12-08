#!/usr/bin/env bash
# NOX OneMind 555 K1 — one existing poller, one source-pinned auto-fix.
# Removes repairable HOLDs. Intentional STOP/Owner/fence and data safety remain.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox
C="$R/control_repo"
P=deploy/nox_onemind_unhold_v1.py
SHA=9925ebbd0eeb0bc9115a6a00ffa105bb433e6b3d
for d in "$R" "$R/state" "$R/control_reports" "$C/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || { echo NOX_K1_ROOT_UNVERIFIED; exit 75; }
done
[[ "$EUID" -eq 0 ]] || { echo NOX_NATIVE_ROOT_REQUIRED; exit 75; }
[[ "$(git -C "$C" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || {
  echo NOX_CONTROL_BRANCH_CHANGED; exit 75;
}
[[ -f "$C/$P" && ! -L "$C/$P" ]] || { echo NOX_AUTOFIX_MISSING; exit 75; }
[[ "$(git -C "$C" rev-parse --verify "HEAD:$P")" == "$SHA" ]] || {
  echo NOX_AUTOFIX_SOURCE_PIN_MISMATCH; exit 75;
}
[[ "$(git -C "$C" hash-object --no-filters "$C/$P")" == "$SHA" ]] || {
  echo NOX_AUTOFIX_WORKTREE_MISMATCH; exit 75;
}
echo NOX_ONEMIND555_AUTOFIX_SOURCE_PIN_VERIFIED
python3 -I -B "$C/$P" --selftest
# Census is allowed even when the Owner has deliberately activated STOP.
set +e
timeout -k 5s 45s python3 -I -B "$C/$P" --audit
AUDIT_RC=$?
timeout -k 5s 750s python3 -I -B "$C/$P" --apply
APPLY_RC=$?
set -e
echo "NOX_ONEMIND555_AUDIT_RC=$AUDIT_RC"
echo "NOX_ONEMIND555_APPLY_RC=$APPLY_RC"
echo "NOX_ONEMIND555_RECEIPT=$R/control_reports/NOX_ONEMIND_UNHOLD_NATIVE_V1.json"
# An RC=0 means physical service census only, NOT COMBANK/S03 acceptance.
if [[ "$AUDIT_RC" -eq 0 && "$APPLY_RC" -eq 0 ]]; then
 echo NOX_ONEMIND555_NATIVE_SERVICE_RECONCILIATION_COMPLETE_TASK_ACCEPTANCE_PENDING
 exit 0
fi
echo NOX_ONEMIND555_PARTIAL_OR_UNKNOWN_NEEDS_NATIVE_READBACK
exit 75
