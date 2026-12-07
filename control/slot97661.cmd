#!/usr/bin/env bash
# NOX HELION MEGAPRINT v13.4 one-print K1 continuation.
# Existing poller only. No duplicate owner, no blind replay, no OS reboot.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox/control_repo
STATE=/workspace/nox/state
REPORTS=/workspace/nox/control_reports
[[ -d "$R/.git" && -d "$STATE" && -d "$REPORTS" ]] || {
  echo HOLD_NO_NATIVE_K1_CHECKOUT
  exit 75
}
[[ "$(git -C "$R" symbolic-ref --quiet --short HEAD)" == "ops-activate" ]] || {
  echo HOLD_WRONG_CONTROL_BRANCH
  exit 75
}
pin() {
  local rel="$1" blob="$2"
  [[ -f "$R/$rel" && ! -L "$R/$rel" ]] || {
    echo "HOLD_MISSING:$rel"
    exit 75
  }
  [[ "$(git -C "$R" rev-parse --verify "HEAD:$rel")" == "$blob" ]] || {
    echo "HOLD_SOURCE_SHA:$rel"
    exit 75
  }
  [[ "$(git -C "$R" hash-object --no-filters "$R/$rel")" == "$blob" ]] || {
    echo "HOLD_WORKTREE_SHA:$rel"
    exit 75
  }
}
pin deploy/nox_v134_reconcile_oneprint.py 85fd934f24a78f07c89e3ed3756092b199314b3f
pin deploy/nox_megafinish_v13_4.py ff7dfc7768886f61ddfdf0f6f5fee3a5f5b8d0c0
pin deploy/nox_k1_megapatch_auto15_v13_3.py cfb7ff4766248fb5c5818f9c069adac148e2f68c
pin deploy/nox_global_cleanup_v13_3.py 5b4cbba7209991dcb756770f1feabf1e2745472e
for n in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
  if [[ -e "$STATE/$n" || -L "$STATE/$n" ]]; then
    echo "HOLD_STOP:$n"
    exit 75
  fi
done
python3 -I -B "$R/deploy/nox_v134_reconcile_oneprint.py" --selftest || {
  echo HOLD_ONEPRINT_SELFTEST
  exit 75
}
echo "NOX_ONEPRINT_V134: incumbent restart reconciliation; exact-only cleanup if native authorized"
timeout -k 8s 850s python3 -I -B "$R/deploy/nox_v134_reconcile_oneprint.py" --apply
