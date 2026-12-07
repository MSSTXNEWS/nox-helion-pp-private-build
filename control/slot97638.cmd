#!/usr/bin/env bash
# NOX K1 independent read-only release receipt audit; HOLD is intentional.
set -Eeuo pipefail
R=/workspace/nox/control_repo
P=deploy/nox_release_receipt_audit_v12_10.py
test -d "$R/.git" || { echo HOLD_NO_NATIVE_REPO; exit 75; }
test -f "$R/$P" && test ! -L "$R/$P" || { echo HOLD_UNTRUSTED_SOURCE; exit 75; }
test "$(git -C "$R" rev-parse --verify "HEAD:$P")" = "8e345682a86ee27fa281cc9e4153e6f5eba14daf" || { echo HOLD_REPOSITORY_REVISION; exit 75; }
test "$(git -C "$R" hash-object --no-filters "$R/$P")" = "8e345682a86ee27fa281cc9e4153e6f5eba14daf" || { echo HOLD_SOURCE_DIRTY; exit 75; }
exec timeout -k 3s 30s python3 -I -B "$R/$P" --audit
