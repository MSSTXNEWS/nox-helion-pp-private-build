#!/usr/bin/env bash
# NOX HELION CORE v2: one exact source-pinned, non-WEB K1 MegaPrint.
# Incumbent ops-activate poller is the only inbound executor.
# Never replay unknown effects, bypass STOP, delete models, run broad restart,
# change owner/queue/COMBANK/S03 or claim full production acceptance.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
CONTROL="$ROOT/control_repo"
STATE="$ROOT/state"
REPORTS="$ROOT/control_reports"
STAGE="$STATE/nox_core_v2_print"
REMOTE="https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git"
BRANCH="codex/nox-core-life-247-20261207"
WANTED="d072d9e049a38a6ee463943f274d5e1b92404f54"
PKG="nox-control/k1_megapatch_20261207"
echo NOX_CORE_MEGA_V2_SLOT_BEGIN
for d in "$ROOT" "$STATE" "$REPORTS" "$CONTROL/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || { echo HOLD_K1_ROOT_OR_CHECKOUT; exit 75; }
done
[[ "$EUID" -eq 0 ]] || { echo HOLD_NATIVE_ROOT_REQUIRED; exit 75; }
command -v git >/dev/null && command -v python3 >/dev/null && command -v timeout >/dev/null || {
  echo HOLD_EXECUTOR_PREREQUISITES; exit 75;
}
[[ "$(git -C "$CONTROL" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || {
  echo HOLD_INCUMBENT_BRANCH_CHANGED; exit 75;
}
for flag in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
  [[ ! -e "$STATE/$flag" && ! -L "$STATE/$flag" ]] || {
    echo "HOLD_STOP:$flag"; exit 75;
  }
done
[[ ! -L "$STAGE" ]] || { echo HOLD_PRIVATE_STAGE_SYMLINK; exit 75; }
if [[ ! -d "$STAGE/.git" ]]; then
  [[ ! -e "$STAGE" ]] || { echo HOLD_STAGE_DIFFERENT_KIND; exit 75; }
  mkdir -m 700 "$STAGE"
  git -C "$STAGE" init -q
  git -C "$STAGE" remote add origin "$REMOTE"
  git -C "$STAGE" config core.sparseCheckout true
  printf '/nox-control/k1_megapatch_20261207/\n' >"$STAGE/.git/info/sparse-checkout"
else
  [[ "$(git -C "$STAGE" remote get-url origin)" == "$REMOTE" ]] || {
    echo HOLD_PRIVATE_STAGE_ORIGIN_DRIFT; exit 75;
  }
  [[ -z "$(git -C "$STAGE" status --porcelain)" ]] || {
    echo HOLD_PRIVATE_STAGE_DIRTY; exit 75;
  }
fi
actual="$(timeout 40 git -C "$STAGE" -c credential.interactive=never ls-remote origin "refs/heads/$BRANCH" 2>/dev/null | cut -f1)" || {
  echo HOLD_PRIVATE_SOURCE_ACCESS; exit 75;
}
[[ "$actual" == "$WANTED" ]] || { echo HOLD_PRIVATE_BRANCH_SHA_DRIFT; exit 75; }
timeout 125 git -C "$STAGE" -c credential.interactive=never fetch -q --depth 1 --filter=blob:none origin "refs/heads/$BRANCH" 2>/dev/null || {
  echo HOLD_PRIVATE_FETCH_FAILED; exit 75;
}
git -C "$STAGE" checkout -q -B "$BRANCH" FETCH_HEAD || {
  echo HOLD_PRIVATE_CHECKOUT_FAILED; exit 75;
}
[[ "$(git -C "$STAGE" rev-parse HEAD)" == "$WANTED" ]] || {
  echo HOLD_PRIVATE_CHECKOUT_PIN; exit 75;
}
[[ -z "$(git -C "$STAGE" status --porcelain)" ]] || {
  echo HOLD_PRIVATE_WORKTREE_DIRTY; exit 75;
}
for rel in nox_core_mega_v2.py nox_core_aq92.json nox_k1_private_receipt.py; do
  f="$STAGE/$PKG/$rel"
  [[ -f "$f" && ! -L "$f" ]] || { echo HOLD_REQUIRED_SOURCE_NOT_REGULAR; exit 75; }
  expected="$(git -C "$STAGE" rev-parse --verify "HEAD:$PKG/$rel")"
  observed="$(git -C "$STAGE" hash-object --no-filters "$f")"
  [[ "$expected" == "$observed" ]] || { echo HOLD_WORKTREE_BLOB_SHA; exit 75; }
done
echo "NOX_CORE_PRIVATE_PIN_VERIFIED:$WANTED"
ENGINE="$STAGE/$PKG/nox_core_mega_v2.py"
PUBLISH="$STAGE/$PKG/nox_k1_private_receipt.py"
python3 -I -B "$ENGINE" --selftest
START="$(date +%s)"
set +e
timeout -k 5s 55s python3 -I -B "$ENGINE" --root "$ROOT" --commit "$WANTED" --once
AUDIT_RC=$?
INSTALL_RC=75
if [[ "$AUDIT_RC" == 0 ]]; then
  timeout -k 5s 65s python3 -I -B "$ENGINE" --root "$ROOT" --commit "$WANTED" --install
  INSTALL_RC=$?
else
  echo HOLD_NATIVE_AUDIT_FAILED_NO_INSTALL
fi
# Existing source-pinned AUTO15 diagnostic only; NO worker install or task claim.
FLEET="$CONTROL/deploy/nox_v136_auto15_native_24x7.py"
EXPECTED_FLEET_BLOB="18511bb6d3b0f5837a9412da2782e043b9ea5a17"
if [[ -f "$FLEET" && ! -L "$FLEET" &&
      "$(git -C "$CONTROL" rev-parse --verify HEAD:deploy/nox_v136_auto15_native_24x7.py 2>/dev/null)" == "$EXPECTED_FLEET_BLOB" &&
      "$(git -C "$CONTROL" hash-object --no-filters "$FLEET")" == "$EXPECTED_FLEET_BLOB" ]]; then
  timeout -k 5s 85s python3 -I -B "$FLEET" --audit >/dev/null
  echo "NOX_AUTO15_EXISTING_AUDIT_RC:$?"
else
  echo HOLD_EXISTING_AUTO15_AUDIT_SOURCE_DRIFT
fi
timeout -k 5s 55s python3 -I -B "$ENGINE" --root "$ROOT" --commit "$WANTED" --once >/dev/null
FINAL_AUDIT_RC=$?
RECEIPT="$REPORTS/NOX_CORE_MEGA_NATIVE.json"
if [[ -f "$RECEIPT" && ! -L "$RECEIPT" &&
     "$(stat -c %Y "$RECEIPT")" -ge "$((START-2))" ]]; then
  timeout -k 5s 95s python3 -I -B "$PUBLISH" --checkout "$STAGE" --receipt "$RECEIPT"
  PUBLISH_RC=$?
else
  echo HOLD_FRESH_NATIVE_RECEIPT_MISSING
  PUBLISH_RC=75
fi
set -e
printf 'NOX_MEGA_AUDIT_RC=%s\nNOX_MEGA_INSTALL_RC=%s\nNOX_MEGA_FINAL_AUDIT_RC=%s\nNOX_MEGA_PRIVATE_PUBLISH_RC=%s\n' \
  "$AUDIT_RC" "$INSTALL_RC" "$FINAL_AUDIT_RC" "$PUBLISH_RC"
if [[ "$INSTALL_RC" == 0 && "$FINAL_AUDIT_RC" == 0 && "$PUBLISH_RC" == 0 ]]; then
  echo NOX_CORE_MEGA_NATIVE_AUDITOR_STARTED_AND_PRIVATE_RECEIPT_SENT_NOT_FULL_CORE_PASS
  exit 0
fi
echo HOLD_NATIVE_MONITOR_OR_RECEIPT_NOT_VERIFIED
exit 75
