#!/usr/bin/env bash
# NOX K1 guarded full boot: G0-G2 existing Supervisor, root-approved
# G3-G4 targeted recovery, incumbent physical AUTO15, Vibe sandbox.
# No shadow owner/queue/COMBANK/S03 writer, no model deletion or reboot.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
CONTROL="$ROOT/control_repo"
STATE="$ROOT/state"
REPORTS="$ROOT/control_reports"
STAGE="$STATE/nox_fullboot_exec_20261208"
SOURCE="https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git"
BRANCH="codex/k1-fullboot-exec-pinned-20261208"
PIN="6e7522ea306aa64b1eacf71adec3e8ae4d179c2c"
PKG=nox-control/k1_megapatch_20261207
echo NOX_K1_PHYSICAL_BOOT_PINNED_START
for dir in "$ROOT" "$CONTROL/.git" "$STATE" "$REPORTS"; do
  [[ -d "$dir" && ! -L "$dir" ]] || {
    echo HOLD_NATIVE_K1_DIRECTORY;exit 75;
  }
done
[[ "$EUID" -eq 0 ]] || { echo HOLD_K1_ROOT_REQUIRED;exit 75; }
command -v git >/dev/null && command -v python3 >/dev/null && command -v timeout >/dev/null || {
  echo HOLD_BOOT_EXEC_DEPS;exit 75;
}
for flag in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
  [[ ! -e "$STATE/$flag" && ! -L "$STATE/$flag" && ! -e "$ROOT/$flag" &&
     ! -L "$ROOT/$flag" ]] || { echo HOLD_OWNER_STOP_ACTIVE;exit 75; }
done
[[ ! -L "$STAGE" ]] || { echo HOLD_RELEASE_STAGE_SYMLINK;exit 75; }
if [[ ! -d "$STAGE/.git" ]]; then
  [[ ! -e "$STAGE" ]] || { echo HOLD_PREEXISTING_STAGE_KIND;exit 75; }
  mkdir -m 700 "$STAGE"
  git -C "$STAGE" init -q
  git -C "$STAGE" remote add origin "$SOURCE"
  git -C "$STAGE" config core.sparseCheckout true
  printf '/nox-control/k1_megapatch_20261207/\n' >"$STAGE/.git/info/sparse-checkout"
else
  [[ "$(git -C "$STAGE" remote get-url origin)" == "$SOURCE" ]] || {
    echo HOLD_RELEASE_ORIGIN_DRIFT;exit 75;
  }
  [[ -z "$(git -C "$STAGE" status --porcelain)" ]] || {
    echo HOLD_RELEASE_STAGE_DIRTY;exit 75;
  }
fi
actual="$(timeout 40 git -C "$STAGE" -c credential.interactive=never ls-remote origin "refs/heads/$BRANCH" 2>/dev/null | cut -f1)" || {
  echo HOLD_PRIVATE_RELEASE_AUTH;exit 75;
}
[[ "$actual" == "$PIN" ]] || {
  echo HOLD_RELEASE_REMOTE_SHA_DRIFT;exit 75;
}
timeout -k 5s 100s git -C "$STAGE" -c credential.interactive=never fetch -q --depth 1 origin "refs/heads/$BRANCH" 2>/dev/null || {
  echo HOLD_RELEASE_FETCH;exit 75;
}
git -C "$STAGE" checkout -q -B "$BRANCH" FETCH_HEAD || {
  echo HOLD_RELEASE_CHECKOUT;exit 75;
}
[[ "$(git -C "$STAGE" rev-parse HEAD)" == "$PIN" ]] || {
  echo HOLD_RELEASE_HEAD_SHA;exit 75;
}
[[ -z "$(git -C "$STAGE" status --porcelain)" ]] || {
  echo HOLD_RELEASE_WORKTREE_DIRTY;exit 75;
}
for rel in nox_native_full_boot_guard_v1.py nox_native_protected_boot_v1.py nox_k1_private_receipt.py NOX_K1_FULL_SERVICE_VIBE_CROSSWALK_v1.json; do
  f="$STAGE/$PKG/$rel"
  [[ -f "$f" && ! -L "$f" ]] || { echo HOLD_PINNED_RELEASE_FILE_MISSING;exit 75; }
  [[ "$(git -C "$STAGE" hash-object --no-filters "$f")" == \
     "$(git -C "$STAGE" rev-parse --verify "HEAD:$PKG/$rel")" ]] || {
    echo HOLD_PINNED_BLOB_SHA_DRIFT;exit 75;
  }
done
echo "NOX_K1_PINNED_SOURCE_VERIFIED:$PIN"
ENGINE="$STAGE/$PKG/nox_native_full_boot_guard_v1.py"
PUSHER="$STAGE/$PKG/nox_k1_private_receipt.py"
REPORT="$REPORTS/NOX_NATIVE_FULL_BOOT_V1.json"
[[ ! -L "$REPORT" ]] || { echo HOLD_REPORT_SYMLINK;exit 75; }
TMP="$(mktemp "$REPORTS/.nox_full_boot_audit.XXXXXX.json")"
timeout -k 5s 35s python3 -I -B "$ENGINE" --root "$ROOT" --audit >"$TMP" || {
  echo HOLD_PRE_BOOT_NATIVE_AUDIT;exit 75;
}
python3 -I -B - "$TMP" <<'PY'
import json,pathlib,sys
p=pathlib.Path(sys.argv[1])
try:
    if p.is_symlink() or p.stat().st_size>50000:raise ValueError("size")
    j=json.loads(p.read_bytes())
    assert j["schema"]=="NOX.K1.GUARDED.FULL_BOOT.v1"
    assert j["status"]=="READ_ONLY_NATIVE_CENSUS_NO_PRODUCTION_ACCEPTANCE"
    assert j["k1_production_accepted"] is False
except (OSError,ValueError,TypeError,KeyError,AssertionError):
    print("HOLD_NATIVE_PRE_BOOT_AUDIT_IDENTITY")
    sys.exit(75)
print("NOX_K1_NATIVE_PRE_BOOT_AUDIT_READBACK_OK_NOT_PRODUCTION_ACCEPTED")
PY
# Every existing source/config/Owner/STOP/resource guard stays active; a HOLD
# is an explicit result, not a reason to bypass policy. No blind replay.
set +e
timeout -k 5s 720s python3 -I -B "$ENGINE" --root "$ROOT" --boot-all >/dev/null
BOOT_RC=$?
set -e
if [[ ! -f "$REPORT" || -L "$REPORT" ]]; then
  echo HOLD_BOOT_NATIVE_RECEIPT_MISSING_POSSIBLE_EFFECT
  exit 75
fi
python3 -I -B - "$REPORT" <<'PY'
import json,pathlib,sys
p=pathlib.Path(sys.argv[1])
try:
    if p.stat().st_size>50000:raise ValueError("size")
    j=json.loads(p.read_bytes())
    if j.get("schema")!="NOX.K1.GUARDED.FULL_BOOT.v1":raise ValueError("schema")
    if j.get("k1_production_accepted") is not False:raise ValueError("false pass")
    if j.get("k1_auto15_production_accepted",False) is not False:raise ValueError("false 15")
    if j.get("vibe_production_code_applied",False) is not False:raise ValueError("false vibe")
except (OSError,ValueError,TypeError):
    print("HOLD_NATIVE_BOOT_RESULT_UNTRUSTED")
    sys.exit(75)
print("NOX_NATIVE_FULL_BOOT_REPORT_SCHEMA_VERIFIED")
PY
set +e
timeout -k 5s 90s python3 -I -B "$PUSHER" --checkout "$STAGE" --receipt "$REPORT"
PUSH_RC=$?
set -e
printf 'NOX_FULL_BOOT_EXEC_RC=%s\nNOX_FULL_BOOT_PRIVATE_PUSH_RC=%s\n' "$BOOT_RC" "$PUSH_RC"
if [[ "$BOOT_RC" == 0 && "$PUSH_RC" == 0 ]]; then
  echo NOX_K1_FULL_BOOT_STAGES_ATTEMPTED_NATIVE_PROOF_PUBLISHED_NOT_COMBANK_PASS
  exit 0
fi
echo HOLD_NATIVE_FULL_BOOT_PARTIAL_OR_PRIVATE_RECEIPT_UNAVAILABLE
exit 75
