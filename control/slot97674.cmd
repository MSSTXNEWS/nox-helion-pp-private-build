#!/usr/bin/env bash
# NOX K1 AUTO15: source-pinned READ-ONLY native proof probe.
# Uses only incumbent approved OwnerPort read_attested_snapshot/read_exact_task_outcome.
# No task claim, no new daemon, no Supervisor/GPU/WEB/weights/COMBANK/S03 write.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
CONTROL="$ROOT/control_repo"
STATE="$ROOT/state"
REPORTS="$ROOT/control_reports"
STAGE="$STATE/nox_auto15_readonly_proof_20261208"
ORIGIN="https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git"
BRANCH="codex/k1-auto15-readonly-proof-20261208"
WANTED="a806419eb237d69bb4c66bba8d5e7ce3340de1c5"
PKG="nox-control/k1_megapatch_20261207"
echo NOX_K1_AUTO15_NATIVE_PROOF_SOURCE_CHECK_BEGIN
for d in "$ROOT" "$CONTROL/.git" "$STATE" "$REPORTS"; do
  [[ -d "$d" && ! -L "$d" ]] || { echo HOLD_K1_NATIVE_ROOT_OR_CHECKOUT; exit 75; }
done
command -v git >/dev/null && command -v python3 >/dev/null && command -v timeout >/dev/null || {
  echo HOLD_EXEC_PREREQUISITES; exit 75;
}
[[ ! -L "$STAGE" ]] || { echo HOLD_PRIVATE_STAGE_SYMLINK; exit 75; }
if [[ ! -d "$STAGE/.git" ]]; then
  [[ ! -e "$STAGE" ]] || { echo HOLD_STAGE_DIFFERENT_KIND; exit 75; }
  mkdir -m 700 "$STAGE"
  git -C "$STAGE" init -q
  git -C "$STAGE" remote add origin "$ORIGIN"
  git -C "$STAGE" config core.sparseCheckout true
  printf '/nox-control/k1_megapatch_20261207/\n' >"$STAGE/.git/info/sparse-checkout"
else
  [[ "$(git -C "$STAGE" remote get-url origin)" == "$ORIGIN" ]] || {
    echo HOLD_PRIVATE_STAGE_ORIGIN_DRIFT; exit 75;
  }
  [[ -z "$(git -C "$STAGE" status --porcelain)" ]] || {
    echo HOLD_PRIVATE_STAGE_DIRTY; exit 75;
  }
fi
actual="$(timeout 40 git -C "$STAGE" -c credential.interactive=never ls-remote origin "refs/heads/$BRANCH" 2>/dev/null | cut -f1)" || {
  echo HOLD_PRIVATE_SOURCE_ACCESS; exit 75;
}
[[ "$actual" == "$WANTED" ]] || {
  echo HOLD_PRIVATE_SOURCE_SHA_DRIFT; exit 75;
}
timeout -k 5s 110s git -C "$STAGE" -c credential.interactive=never fetch -q --depth 1 origin "refs/heads/$BRANCH" 2>/dev/null || {
  echo HOLD_PRIVATE_FETCH; exit 75;
}
git -C "$STAGE" checkout -q -B "$BRANCH" FETCH_HEAD || {
  echo HOLD_PRIVATE_CHECKOUT; exit 75;
}
[[ "$(git -C "$STAGE" rev-parse HEAD)" == "$WANTED" ]] || {
  echo HOLD_PRIVATE_CHECKOUT_PIN; exit 75;
}
[[ -z "$(git -C "$STAGE" status --porcelain)" ]] || {
  echo HOLD_PRIVATE_WORKTREE_DIRTY; exit 75;
}
for rel in nox_auto15_exact_native_evidence_v1.py nox_k1_private_receipt.py; do
  f="$STAGE/$PKG/$rel"
  [[ -f "$f" && ! -L "$f" ]] || { echo HOLD_REQUIRED_SOURCE_NOT_REGULAR; exit 75; }
  expected="$(git -C "$STAGE" rev-parse --verify "HEAD:$PKG/$rel")"
  observed="$(git -C "$STAGE" hash-object --no-filters "$f")"
  [[ "$expected" == "$observed" ]] || { echo HOLD_SOURCE_BLOB_MISMATCH; exit 75; }
done
echo "NOX_K1_AUTO15_PRIVATE_PIN_VERIFIED:$WANTED"
ENGINE="$STAGE/$PKG/nox_auto15_exact_native_evidence_v1.py"
PUBLISH="$STAGE/$PKG/nox_k1_private_receipt.py"
OUTPUT="$REPORTS/NOX_AUTO15_NATIVE_EVIDENCE_v1.json"
[[ ! -L "$OUTPUT" ]] || { echo HOLD_RECEIPT_SYMLINK; exit 75; }
TMP="$(mktemp "$REPORTS/.nox-auto15-evidence.XXXXXXXX.json")"
set +e
timeout -k 5s 80s python3 -I -B "$ENGINE" --root "$ROOT" --audit >"$TMP"
AUDIT_RC=$?
set -e
if ! python3 -I -B - "$TMP" <<'PY'
import json,pathlib,sys
p=pathlib.Path(sys.argv[1])
try:
    if p.is_symlink() or p.stat().st_size>50000:raise ValueError("size")
    j=json.loads(p.read_bytes())
    if not isinstance(j,dict) or j.get("schema")!="NOX.AUTO15.ExactNativeEvidence.v1":raise ValueError("schema")
    if j.get("production_full_auto15_accepted") is not False:raise ValueError("false pass")
    if not isinstance(j.get("status"),str):raise ValueError("status")
except (OSError,ValueError,TypeError):
    print("HOLD_NATIVE_AUDIT_RESULT_UNTRUSTED")
    sys.exit(75)
print("NOX_AUTO15_NATIVE_EVIDENCE_RESULT_SCHEMA_VERIFIED")
PY
then
  echo "HOLD_NATIVE_AUDIT_RC:$AUDIT_RC"
  exit 75
fi
# File contains only native evidence, never executed by the shell.
mv -f "$TMP" "$OUTPUT"
set +e
timeout -k 5s 95s python3 -I -B "$PUBLISH" --checkout "$STAGE" --receipt "$OUTPUT"
PUSH_RC=$?
set -e
printf 'NOX_AUTO15_NATIVE_AUDIT_RC=%s\nNOX_AUTO15_PRIVATE_RECEIPT_RC=%s\n' "$AUDIT_RC" "$PUSH_RC"
if [[ "$PUSH_RC" == 0 ]]; then
  echo NOX_K1_AUTO15_NATIVE_READ_ONLY_EVIDENCE_SENT_NOT_PRODUCTION_ACCEPTANCE
  exit 0
fi
echo HOLD_NATIVE_READ_ONLY_REPORT_LOCAL_PRIVATE_DELIVERY_UNVERIFIED
exit 75
