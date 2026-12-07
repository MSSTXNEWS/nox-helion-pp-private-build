#!/usr/bin/env bash
# NOX K1 CORE one-print source-pinned, single command via incumbent poller.
# This script only installs a NON-WEB read-only Supervisor observer.
# No cold weights are deleted; no new owner/queue/COMBANK/S03 writer exists.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
STATE="$ROOT/state"
REPORTS="$ROOT/control_reports"
CONTROL="$ROOT/control_repo"
STAGE="$STATE/nox_core_private_print"
ORIGIN="https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git"
BRANCH="codex/nox-core-life-247-20261207"
WANTED="4b75acf1ef57c3513f6f9e0042d73ecc788a0224"
PKG="nox-control/k1_megapatch_20261207"
printf '%s\n' "NOX_CORE_SLOT97671_BEGIN" "NOX_CORE_SCOPE=NON_WEB"
[[ "$EUID" -eq 0 ]] || { echo HOLD_K1_ROOT_REQUIRED; exit 75; }
for d in "$ROOT" "$STATE" "$REPORTS" "$CONTROL/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || { echo HOLD_NATIVE_K1_DIRECTORY; exit 75; }
done
[[ "$(git -C "$CONTROL" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || {
  echo HOLD_INCUMBENT_CONTROL_BRANCH; exit 75;
}
for stop in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
  [[ ! -e "$STATE/$stop" && ! -L "$STATE/$stop" ]] || {
    echo "HOLD_NATIVE_STOP:$stop"; exit 75;
  }
done
if command -v systemctl >/dev/null 2>&1 && systemctl is-active --quiet nox-k1-model-policy; then
  echo HOLD_PREEXISTING_SYSTEMD_MODEL_OBSERVER; exit 75
fi
command -v git >/dev/null && command -v python3 >/dev/null && command -v timeout >/dev/null || {
  echo HOLD_NATIVE_TOOLS; exit 75;
}
[[ ! -L "$STAGE" ]] || { echo HOLD_PRIVATE_STAGE_SYMLINK; exit 75; }
if [[ ! -d "$STAGE/.git" ]]; then
  [[ ! -e "$STAGE" ]] || { echo HOLD_PRIVATE_STAGE_EXISTS_UNVERIFIED; exit 75; }
  mkdir -m 700 "$STAGE"
  git -C "$STAGE" init -q
  git -C "$STAGE" remote add origin "$ORIGIN"
  git -C "$STAGE" config core.sparseCheckout true
  printf '/nox-control/k1_megapatch_20261207/\n' >"$STAGE/.git/info/sparse-checkout"
else
  [[ "$(git -C "$STAGE" remote get-url origin)" == "$ORIGIN" ]] || {
    echo HOLD_PRIVATE_STAGE_REMOTE_CHANGED; exit 75;
  }
  [[ -z "$(git -C "$STAGE" status --porcelain)" ]] || {
    echo HOLD_PRIVATE_STAGE_DIRTY; exit 75;
  }
fi
REMOTE_HEAD="$(timeout 40 git -C "$STAGE" -c credential.interactive=never ls-remote origin "refs/heads/$BRANCH" 2>/dev/null | cut -f1)" || {
  echo HOLD_PRIVATE_GITLAB_NOT_AUTHENTICATED; exit 75;
}
[[ "$REMOTE_HEAD" == "$WANTED" ]] || {
  echo HOLD_PINNED_PRIVATE_BRANCH_DRIFT; exit 75;
}
timeout 120 git -C "$STAGE" -c credential.interactive=never fetch -q --depth 1 --filter=blob:none origin "refs/heads/$BRANCH" 2>/dev/null || {
  echo HOLD_PRIVATE_SPARSE_FETCH; exit 75;
}
git -C "$STAGE" checkout -q -B "$BRANCH" FETCH_HEAD || {
  echo HOLD_PRIVATE_CHECKOUT; exit 75;
}
[[ "$(git -C "$STAGE" rev-parse HEAD)" == "$WANTED" ]] || {
  echo HOLD_PRIVATE_SOURCE_REVISION; exit 75;
}
[[ -z "$(git -C "$STAGE" status --porcelain)" ]] || {
  echo HOLD_PRIVATE_WORKTREE_CHANGED; exit 75;
}
SCRIPT="$STAGE/$PKG/nox_core_print.py"
PUBLISH="$STAGE/$PKG/nox_k1_private_receipt.py"
[[ -f "$SCRIPT" && -f "$PUBLISH" && ! -L "$SCRIPT" && ! -L "$PUBLISH" ]] || {
  echo HOLD_MISSING_PRIVATE_EXECUTOR; exit 75;
}
printf '%s\n' "NOX_CORE_PRIVATE_PIN_VERIFIED=$WANTED"
STARTED="$(date +%s)"
set +e
timeout -k 5s 45s python3 -I -B "$SCRIPT" --root "$ROOT" --checkout "$STAGE" --commit "$WANTED" --plan
PLAN_RC=$?
INSTALL_RC=75
if [[ "$PLAN_RC" == 0 ]]; then
  timeout -k 5s 65s python3 -I -B "$SCRIPT" --root "$ROOT" --checkout "$STAGE" --commit "$WANTED" --install
  INSTALL_RC=$?
else
  echo HOLD_NATIVE_PLAN_DENIED
fi
RECEIPT="$REPORTS/NOX_CORE_ONEPRINT_NATIVE.json"
if [[ -f "$RECEIPT" && ! -L "$RECEIPT" && "$(stat -c %Y "$RECEIPT")" -ge "$((STARTED-2))" ]]; then
  timeout -k 5s 90s python3 -I -B "$PUBLISH" --checkout "$STAGE" --receipt "$RECEIPT"
  PUBLISH_RC=$?
else
  echo HOLD_NATIVE_RECEIPT_MISSING_OR_STALE
  PUBLISH_RC=75
fi
set -e
printf 'NOX_CORE_NATIVE_PLAN_RC=%s\nNOX_CORE_NATIVE_INSTALL_RC=%s\nNOX_CORE_PRIVATE_PUBLISH_RC=%s\n' "$PLAN_RC" "$INSTALL_RC" "$PUBLISH_RC"
if [[ "$INSTALL_RC" == 0 && "$PUBLISH_RC" == 0 ]]; then
  echo NOX_CORE_K1_OBSERVER_DISPATCHED_AND_PRIVATE_RECEIPT_PUBLISHED
  exit 0
fi
echo HOLD_NATIVE_OBSERVER_OR_RECEIPT_NOT_ATTESTED
exit 75
