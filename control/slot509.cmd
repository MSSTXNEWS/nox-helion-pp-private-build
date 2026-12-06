set -Eeuo pipefail
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
CHECKOUT="$ROOT/state/nox_v12_private_checkout"
ORIGIN=https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git
BRANCH=nox-v12-3coders-private-cleanroom-20261207
WANTED=c65af716619d0596440163a77e028407fb0ddbac
printf '%s\n' 'NOX_V12_MEGA_REMOTE=START' 'NOX_V12_MODE=PRIVATE_SOURCE_ONLY'
test -d "$ROOT/state" || { echo NOX_V12_HOLD=ROOT_NOT_READY; exit 75; }
command -v git >/dev/null || { echo NOX_V12_HOLD=NO_GIT; exit 75; }
command -v timeout >/dev/null || { echo NOX_V12_HOLD=NO_TIMEOUT; exit 75; }
python3 - "$ROOT" <<'PY'
import os,sys
fs=os.statvfs(sys.argv[1])
free=fs.f_bavail*fs.f_frsize
print("NOX_V12_START_DISK_GIB=%.2f"%(free/1073741824))
if free<5.3*1073741824:
    print("NOX_V12_HOLD=DISK_BELOW_5_3_GIB")
    raise SystemExit(75)
PY
# Authentication is inherited from K1's already configured Git client if present.
# Never ask for, print, copy, create, or embed a token.
REMOTE_HEAD="$(timeout 40 git -c credential.interactive=never ls-remote "$ORIGIN" "refs/heads/$BRANCH" 2>/dev/null | cut -f1)" || {
  echo NOX_V12_HOLD=PRIVATE_GITLAB_NOT_ACCESSIBLE
  exit 75
}
test "$REMOTE_HEAD" = "$WANTED" || {
  echo NOX_V12_HOLD=PRIVATE_SOURCE_REVISION_CHANGED
  exit 75
}
umask 077
mkdir -p "$CHECKOUT"
if test ! -d "$CHECKOUT/.git"; then
    git -C "$CHECKOUT" init -q
    git -C "$CHECKOUT" remote add origin "$ORIGIN"
    git -C "$CHECKOUT" config core.sparseCheckout true
    printf '/proprietary/\n/.gitlab-ci.yml\n' >"$CHECKOUT/.git/info/sparse-checkout"
elif test -n "$(git -C "$CHECKOUT" status --porcelain 2>/dev/null)"; then
    echo NOX_V12_HOLD=PRIVATE_STAGE_DIRTY
    exit 75
fi
timeout 90 git -C "$CHECKOUT" -c credential.interactive=never fetch -q --depth 1 --filter=blob:none origin "refs/heads/$BRANCH" 2>/dev/null || {
  echo NOX_V12_HOLD=PRIVATE_SPARSE_FETCH_FAILED
  exit 75
}
git -C "$CHECKOUT" checkout -q -B "$BRANCH" FETCH_HEAD || {
  echo NOX_V12_HOLD=PRIVATE_CHECKOUT_FAILED
  exit 75
}
test "$(git -C "$CHECKOUT" rev-parse HEAD)" = "$WANTED" || {
  echo NOX_V12_HOLD=PRIVATE_HEAD_MISMATCH
  exit 75
}
test -f "$CHECKOUT/proprietary/nox_v12_megabundle_install.sh" || {
  echo NOX_V12_HOLD=INSTALLER_MISSING
  exit 75
}
echo NOX_V12_PRIVATE_SOURCE=VERIFIED
bash "$CHECKOUT/proprietary/nox_v12_megabundle_install.sh"
echo NOX_V12_K1_INSTALLER=COMPLETED_OBSERVER_ONLY
echo NOX_V12_SIX_AUTO=REQUIRES_AUTHORITATIVE_CLAIMS
