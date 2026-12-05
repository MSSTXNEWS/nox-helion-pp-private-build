set -eu
umask 077
r=/workspace/nox
test -d "$r/control_reports" && test ! -L "$r/control_reports" || exit 78
cd "$r/control_repo"
test ! -L "$r/control_repo" || exit 78
timeout 15s git fetch -q --depth=1 origin nox-exec4-v42-review
t=$(mktemp)
trap 'rm -f -- "$t"' EXIT
git show 042f9929470ec376d38a35206cbc14befc18193b:deploy/nox_v4/k1_passport.py > "$t"
test "$(git hash-object "$t")" = 50d446f0b1f7757ed9c0fcdce19c482ad64b4c96 || exit 78
out=$r/control_reports/NOX-EXEC4-K1-PASSPORT-486.json
if [ -e "$out" ] || [ -L "$out" ]; then
  echo 'HOLD: existing passport kept unchanged'
  exit 75
fi
timeout 90s python3 -I -B "$t" --workspace /workspace/nox --label K1 --expect-hostname C.62038702 --output "$out"
