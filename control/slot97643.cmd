#!/usr/bin/env bash
# NOX K1 stage 4: final physical readback, not a fake PASS.
# Script saves local JSON and returns 75 if native end-to-end proofs are absent.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git" || { echo HOLD_NO_NATIVE_REPO; exit 75; }
check() {
  test -f "$R/$1" && test ! -L "$R/$1" || { echo "HOLD_FILE:$1"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$1")" = "$2" || { echo "HOLD_GIT_PIN:$1"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$1")" = "$2" || { echo "HOLD_WORKTREE_PIN:$1"; exit 75; }
}
check deploy/nox_final_acceptance_v12_11.py bb23f9dee3df31e730aa062fbc66de95c495b54c
check deploy/nox_micro_weight_proof_v12_10.py c00d677a5b6fb4dfc7a3670fe718a80511a2418a
timeout -k 2s 15s python3 -I -B "$R/deploy/nox_final_acceptance_v12_11.py" --selftest
echo "NOX_V1211_NATIVE_RELEASE_AUDIT_ATTEMPT=STARTING"
exec timeout -k 8s 800s python3 -I -B "$R/deploy/nox_release_receipt_audit_v12_10.py" --audit
