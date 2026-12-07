#!/usr/bin/env bash
# NOX v13.5 — incumbent K1 poller stage reconcile; fail-closed.
# No second scheduler/owner/queue; no unconditional host OS reboot.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox/control_repo
STATE=/workspace/nox/state
[[ -d "$R/.git" && -d "$STATE" && -d /workspace/nox/control_reports ]] || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
[[ "$(git -C "$R" symbolic-ref --quiet --short HEAD)" == "ops-activate" ]] || { echo HOLD_WRONG_CONTROL_BRANCH; exit 75; }
pin() {
  local rel="$1" blob="$2"
  [[ -f "$R/$rel" && ! -L "$R/$rel" ]] || { echo "HOLD_MISSING:$rel"; exit 75; }
  [[ "$(git -C "$R" rev-parse --verify "HEAD:$rel")" == "$blob" ]] || { echo "HOLD_SOURCE_SHA:$rel"; exit 75; }
  [[ "$(git -C "$R" hash-object --no-filters "$R/$rel")" == "$blob" ]] || { echo "HOLD_WORKTREE_SHA:$rel"; exit 75; }
}
pin deploy/nox_v135_full_activation.py b0b3a43490ad6abaabb6ee01141586764d2b6540
pin deploy/nox_v134_reconcile_oneprint.py 85fd934f24a78f07c89e3ed3756092b199314b3f
pin deploy/nox_megarelease_v12_12.py 3ca458f2fd71d531863b0f641957b17be97a9616
python3 -I -B "$R/deploy/nox_v135_full_activation.py" --mode selftest
echo "NOX_V135_K1_STAGE_RECONCILE: pinned-native-source, no blind replay"
timeout -k 8s 820s python3 -I -B "$R/deploy/nox_v135_full_activation.py" --mode reconcile
