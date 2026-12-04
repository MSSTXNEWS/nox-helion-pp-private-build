set -eu
umask 077
src=/workspace/nox/control_repo/publish/01-backend/web-auth-canary/
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
for file in release_preflight.py web_bridge_guarded.py; do
  test -f "$src/$file" && test ! -L "$src/$file" || exit 78
  cp -- "$src/$file" .
done
sha256sum --strict --check --quiet <<'NOX_SWITCH_PINS'
4874850f83cfb9955fc8144c4f45e8c915521de68b32c3b599ac1aa81586845a  release_preflight.py
24e03008945b395cea47eaa414a3c10ce5040e3373eae52eae48618ed8c5b626  web_bridge_guarded.py
NOX_SWITCH_PINS
timeout 75s env -i HOME="$tmp" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -B release_preflight.py
