set -eu
umask 077
root=/workspace/nox
src=$root/control_repo/publish/01-backend/web-auth-canary/
guard=$root/staging/exec3-wave1-integrated-v1/publish/01-backend/backend-exec3/nox_owner_guard.py
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
for file in "$guard" "$src/web_bridge_guarded.py" "$src/test_web_bridge_guarded.py"; do
  test -f "$file" && test ! -L "$file" || exit 78
  cp -- "$file" .
done
sha256sum --strict --check --quiet <<'NOX_PINS'
cd5db2a23503b11702fd88ab9ffa90cacda64913b35b6181865a5a3c2ed098f4  nox_owner_guard.py
24e03008945b395cea47eaa414a3c10ce5040e3373eae52eae48618ed8c5b626  web_bridge_guarded.py
498e5c766dbf3ec0d3812cf098cbba26fd653d49a365e68e3666ee87062d26c7  test_web_bridge_guarded.py
NOX_PINS
timeout 35s python3 -B -m unittest -q test_web_bridge_guarded
printf '%s\n' 'VERIFY two_turn_loopback_owner_auth PASS live_activation=false'
