set -eu
umask 077
r=/workspace/nox
src=$r/control_repo/publish/09-ops/exec3-api-acceptance
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
for file in verify_stage.py api_accept.py; do
  test -f "$src/$file" && test ! -L "$src/$file" || exit 78
  cp -- "$src/$file" .
done
sha256sum --strict --check --quiet <<'NOX_PINS'
16fc214f29719e2faba49a6cc893add0a8f37c4453f42c2af7eea61318cb87ed  verify_stage.py
3b673adb1379fff3b2a9949c2353efcbcf92ebc36508df33ee118d8f3125b86e  api_accept.py
NOX_PINS
stage=0
live=0
timeout 30s python3 -IB verify_stage.py || stage=$?
timeout 125s python3 -IB api_accept.py || live=$?
printf 'NOX_EXEC3_API_ACCEPTANCE stage_rc=%s live_rc=%s candidate_activation=false browser_required=false\n' "$stage" "$live"
if [ "$stage" -ne 0 ]; then exit 79; fi
exit "$live"
