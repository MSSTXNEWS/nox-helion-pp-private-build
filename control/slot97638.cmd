#!/usr/bin/env bash
# NOX K1 independent read-only release receipt audit; HOLD is intentional.
set -Eeuo pipefail
R=/workspace/nox/control_repo
P=deploy/nox_release_receipt_audit_v12_10.py
test -d "$R/.git" || { echo HOLD_NO_NATIVE_REPO; exit 75; }
test -f "$R/$P" && test ! -L "$R/$P" || { echo HOLD_UNTRUSTED_SOURCE; exit 75; }
test "$(git -C "$R" rev-parse --verify "HEAD:$P")" = "5af137869b95b37b9a89369063860ad9d1957086" || { echo HOLD_REPOSITORY_REVISION; exit 75; }
test "$(git -C "$R" hash-object --no-filters "$R/$P")" = "5af137869b95b37b9a89369063860ad9d1957086" || { echo HOLD_SOURCE_DIRTY; exit 75; }
Q=deploy/nox_micro_weight_proof_v12_10.py
test -f "$R/$Q" && test ! -L "$R/$Q" || { echo HOLD_PROOF_MISSING; exit 75; }
test "$(git -C "$R" rev-parse --verify "HEAD:$Q")" = "c00d677a5b6fb4dfc7a3670fe718a80511a2418a" || { echo HOLD_PROOF_REPO_PIN; exit 75; }
test "$(git -C "$R" hash-object --no-filters "$R/$Q")" = "c00d677a5b6fb4dfc7a3670fe718a80511a2418a" || { echo HOLD_PROOF_WORKTREE_PIN; exit 75; }
echo "NOX_V1210_K1_PHYSICAL_RELEASE_AUDIT=STARTING NO_DELETION=1"
exec timeout -k 5s 790s python3 -I -B "$R/$P" --audit
