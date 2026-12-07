#!/usr/bin/env bash
# NOX K1 SAFE SOURCE PIN RECOVERY — only after proven pre-effect SHA drift.
# Existing poller, owner, STOP, queue and web are never replaced/restarted.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
CONTROL="$ROOT/control_repo"
STATE="$ROOT/state"
REPORTS="$ROOT/control_reports"
PREVIOUS="$REPORTS/slot97672.txt"
STAGE="$STATE/nox_core_v2_pinned_release"
SOURCE="https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git"
BRANCH="codex/k1-megaprint-v2-pinned-20261207"
WANTED="d072d9e049a38a6ee463943f274d5e1b92404f54"
PKG="nox-control/k1_megapatch_20261207"
echo NOX_K1_V2_PINNED_RECOVERY_START
[[ "$EUID" -eq 0 ]] || { echo HOLD_K1_ROOT_REQUIRED; exit 75; }
for d in "$ROOT" "$CONTROL/.git" "$STATE" "$REPORTS"; do
  [[ -d "$d" && ! -L "$d" ]] || { echo HOLD_K1_NATIVE_DIR; exit 75; }
done
for flag in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
  [[ ! -e "$STATE/$flag" && ! -L "$STATE/$flag" ]] || { echo "HOLD_K1_STOP:$flag"; exit 75; }
done
[[ -f "$PREVIOUS" && ! -L "$PREVIOUS" ]] || {
  echo HOLD_NO_PREVIOUS_NATIVE_RECEIPT_DO_NOT_REPLAY; exit 75;
}
# The *only* eligible previous failure was source branch HEAD drift BEFORE any
# code fetch, install, write or process start. Any other state is UNKNOWN.
python3 -I -B - "$STATE/control_hashes.json" "$CONTROL/control/slot97672.cmd" "$PREVIOUS" <<'PY'
import hashlib,json,pathlib,re,sys
cursor,source,receipt=map(pathlib.Path,sys.argv[1:])
try:
    assert not any(p.is_symlink() for p in (cursor,source,receipt))
    if cursor.stat().st_size>100_000 or source.stat().st_size>20_000 or receipt.stat().st_size>200_000:
        raise ValueError("untrusted sizes")
    hashes=json.loads(cursor.read_text())
    content=source.read_bytes()
    text=receipt.read_text(errors="replace")
    observed=hashlib.sha256(content).hexdigest()[:16]
    assert hashes.get("slot97672.cmd")==observed, "cursor does not match previous source"
    assert re.search(r"\brc=75\b",text), "prior exit code missing"
    assert "HOLD_PRIVATE_BRANCH_SHA_DRIFT" in text, "not a verified pre-effect hold"
    assert "NOX_CORE_MEGA_NATIVE_AUDITOR_STARTED" not in text, "prior effect may exist"
    print("PRIOR_PRE_EFFECT_SHA_DRIFT_VERIFIED_NO_PRIOR_RELEASE_EFFECT")
except Exception as exc:
    print("HOLD_PREVIOUS_EFFECT_NOT_SAFELY_RESOLVED")
    sys.exit(75)
PY
[[ ! -L "$STAGE" ]] || { echo HOLD_RELEASE_STAGE_SYMLINK; exit 75; }
if [[ ! -d "$STAGE/.git" ]]; then
  [[ ! -e "$STAGE" ]] || { echo HOLD_RELEASE_STAGE_EXISTS; exit 75; }
  mkdir -m 700 "$STAGE"
  git -C "$STAGE" init -q
  git -C "$STAGE" remote add origin "$SOURCE"
  git -C "$STAGE" config core.sparseCheckout true
  printf '/nox-control/k1_megapatch_20261207/\n' >"$STAGE/.git/info/sparse-checkout"
else
  [[ "$(git -C "$STAGE" remote get-url origin)" == "$SOURCE" ]] || {
    echo HOLD_PRIVATE_RELEASE_REMOTE; exit 75;
  }
  [[ -z "$(git -C "$STAGE" status --porcelain)" ]] || {
    echo HOLD_PRIVATE_STAGE_DIRTY; exit 75;
  }
fi
remote="$(timeout 40 git -C "$STAGE" -c credential.interactive=never ls-remote origin "refs/heads/$BRANCH" 2>/dev/null | cut -f1)" || {
  echo HOLD_PRIVATE_RELEASE_AUTH; exit 75;
}
[[ "$remote" == "$WANTED" ]] || {
  echo HOLD_PRIVATE_RELEASE_REF_DRIFT; exit 75;
}
timeout 125 git -C "$STAGE" -c credential.interactive=never fetch -q --depth 1 origin "refs/heads/$BRANCH" 2>/dev/null || {
  echo HOLD_PRIVATE_RELEASE_FETCH; exit 75;
}
git -C "$STAGE" checkout -q -B "$BRANCH" FETCH_HEAD || {
  echo HOLD_PRIVATE_RELEASE_CHECKOUT; exit 75;
}
[[ "$(git -C "$STAGE" rev-parse HEAD)" == "$WANTED" ]] || {
  echo HOLD_PINNED_COMMIT_MISMATCH; exit 75;
}
[[ -z "$(git -C "$STAGE" status --porcelain)" ]] || {
  echo HOLD_RELEASE_WORKTREE_CHANGED; exit 75;
}
for f in nox_core_mega_v2.py nox_core_aq92.json nox_k1_private_receipt.py; do
  rel="$PKG/$f"
  local="$STAGE/$rel"
  [[ -f "$local" && ! -L "$local" ]] || {
    echo HOLD_RELEASE_SOURCE_FILE; exit 75;
  }
  [[ "$(git -C "$STAGE" rev-parse --verify "HEAD:$rel")" == \
     "$(git -C "$STAGE" hash-object --no-filters "$local")" ]] || {
    echo HOLD_RELEASE_SOURCE_FILE_SHA; exit 75;
  }
done
echo "NOX_RELEASE_SOURCE_SHA:$WANTED"
ENGINE="$STAGE/$PKG/nox_core_mega_v2.py"
PUBLISH="$STAGE/$PKG/nox_k1_private_receipt.py"
timeout -k 5s 45s python3 -I -B "$ENGINE" --selftest
START="$(date +%s)"
set +e
timeout -k 5s 65s python3 -I -B "$ENGINE" --root "$ROOT" --commit "$WANTED" --once >/dev/null
AUDIT_RC=$?
INSTALL_RC=75
if [[ "$AUDIT_RC" == 0 ]]; then
  timeout -k 5s 65s python3 -I -B "$ENGINE" --root "$ROOT" --commit "$WANTED" --install
  INSTALL_RC=$?
else
  echo HOLD_RELEASE_PREAUDIT
fi
timeout -k 5s 55s python3 -I -B "$ENGINE" --root "$ROOT" --commit "$WANTED" --once >/dev/null
POST_RC=$?
RECEIPT="$REPORTS/NOX_CORE_MEGA_NATIVE.json"
if [[ -f "$RECEIPT" && ! -L "$RECEIPT" &&
     "$(stat -c %Y "$RECEIPT")" -ge "$((START-2))" ]]; then
  timeout -k 5s 95s python3 -I -B "$PUBLISH" --checkout "$STAGE" --receipt "$RECEIPT"
  PUBLISH_RC=$?
else
  echo HOLD_NEW_NATIVE_RECEIPT_MISSING
  PUBLISH_RC=75
fi
set -e
printf 'NOX_RECOVERY_AUDIT_RC=%s\nNOX_RECOVERY_INSTALL_RC=%s\nNOX_RECOVERY_POST_RC=%s\nNOX_RECOVERY_PRIVATE_PUSH_RC=%s\n' \
  "$AUDIT_RC" "$INSTALL_RC" "$POST_RC" "$PUBLISH_RC"
if [[ "$AUDIT_RC" == 0 && "$INSTALL_RC" == 0 &&
      "$POST_RC" == 0 && "$PUBLISH_RC" == 0 ]]; then
  echo NOX_K1_MONITOR_PINNED_NATIVE_RECEIPT_WRITTEN_AND_PRIVATE_PUBLISHED_NOT_FULL_CORE_PASS
  exit 0
fi
echo HOLD_NATIVE_RESULT_UNKNOWN_OR_PARTIAL_NO_REPLAY
exit 75
