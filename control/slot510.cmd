#!/usr/bin/env bash
# NOX K1 — delivery of one CI-validated PRIVATE v12 bundle.
# Does not copy proprietary sources into this public control channel.
# Exact commit only; fails closed on unknown auth, disk, STOP, branch or source.
set -Eeuo pipefail
export GIT_TERMINAL_PROMPT=0
umask 077
ROOT=/workspace/nox
CHECKOUT="$ROOT/state/nox_v12_private_checkout_510"
ORIGIN=https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git
BRANCH=nox-v12-3coders-private-cleanroom-20261207
PIN=acd43aa49fae5e46391bffb5725bfea54c4af4b0
status(){ printf 'NOX_V12_510=%s\n' "$1"; }
hold(){ status "HOLD_$1"; exit 75; }
status "BEGIN"
test -d "$ROOT/state" && test -d "$ROOT/ops" || hold "K1_LAYOUT_NOT_VERIFIED"
for program in git python3 timeout; do command -v "$program" >/dev/null 2>&1 || hold "MISSING_RUNTIME"; done
python3 - "$ROOT" <<'PY' || exit 75
import os,sys
fs=os.statvfs(sys.argv[1])
free=fs.f_bavail*fs.f_frsize/1073741824
print("NOX_V12_510_FREE_GIB=%.3f"%free)
if free<5.3:
    print("NOX_V12_510=HOLD_DISK_PRESSURE")
    sys.exit(75)
PY
# No private credentials transmitted via GitHub. K1 must already be authorized.
REMOTE="$(timeout 40 git -c credential.interactive=never ls-remote "$ORIGIN" "refs/heads/$BRANCH" 2>/dev/null | cut -f1)" || hold "PRIVATE_GITLAB_NOT_ACCESSIBLE"
test "$REMOTE" = "$PIN" || hold "PRIVATE_COMMIT_CHANGED"
mkdir -p "$CHECKOUT"
if test ! -d "$CHECKOUT/.git"; then
    git -C "$CHECKOUT" init -q || hold "INIT_FAILED"
    git -C "$CHECKOUT" remote add origin "$ORIGIN" || hold "REMOTE_FAILED"
    git -C "$CHECKOUT" config core.sparseCheckout true || hold "SPARSE_CONFIG"
    printf '/proprietary/\n/.gitlab-ci.yml\n' > "$CHECKOUT/.git/info/sparse-checkout"
else
    test "$(git -C "$CHECKOUT" remote get-url origin)" = "$ORIGIN" || hold "REMOTE_CHANGED"
    test -z "$(git -C "$CHECKOUT" status --porcelain)" || hold "DIRTY_CHECKOUT"
fi
timeout 90 git -C "$CHECKOUT" -c credential.interactive=never fetch -q --depth 1 --filter=blob:none origin "refs/heads/$BRANCH" 2>/dev/null || hold "PRIVATE_FETCH_FAILED"
git -C "$CHECKOUT" checkout -q -B "$BRANCH" FETCH_HEAD || hold "PRIVATE_CHECKOUT_FAILED"
test "$(git -C "$CHECKOUT" rev-parse HEAD)" = "$PIN" || hold "COMMIT_SHA_MISMATCH"
INSTALLER="$CHECKOUT/proprietary/nox_v12_megabundle_install.sh"
test -f "$INSTALLER" && test ! -L "$INSTALLER" || hold "INSTALLER_MISSING"
status "PINNED_SOURCE_VERIFIED"
timeout 150 bash "$INSTALLER" || hold "INSTALLER_REJECTED"
status "OBSERVER_INSTALLER_FINISHED"
supervisorctl status nox_v12_continuity 2>/dev/null | cut -c1-130 || true
python3 - "$ROOT" <<'PY'
import json,pathlib,sys
state=pathlib.Path(sys.argv[1])/"state/nox_v12_continuity/latest.json"
try:
    d=json.loads(state.read_text())
    print("NOX_V12_510_OBSERVED_STATE="+str(d.get("state","UNKNOWN")))
    print("NOX_V12_510_INCIDENT_COUNT="+str(len(d.get("incidents",[]))))
    print("NOX_V12_510_CANON="+str(d.get("canon_v12",{}).get("status","UNVERIFIED")))
except (OSError,ValueError):
    print("NOX_V12_510=HOLD_NO_OBSERVER_REPORT")
PY
status "PRODUCTION_SIX_AUTO_NOT_YET_ATTESTED"
