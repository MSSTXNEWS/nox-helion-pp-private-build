set -eu
umask 077
src=/workspace/nox/control_repo
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
cat > pins <<'NOX_EOF'
ce51a290598c9f23dc465eb530dd7a0d5ee611fdb3a2be1c8467572ba9ebc9f5  publish/03-memory/life-exec3/brain_bus.mjs
54788d7342956cd013836b523f84779bc07565bcc9ec3b392eaabb54f71dbf75  publish/03-memory/life-exec3/copy_lint.mjs
f07125d61dd043999d710baf1904cd1e3fd76dd1cd724a537d745941bb9adaf3  publish/03-memory/life-exec3/test_brain.mjs
e86d4c8e7cf07d648baa88720632632269ab0885d96e0f6afcfa60d433904e20  publish/04-cascade/cascade-exec3/fx_controller.mjs
16d1b78fc8de8447ba9db4f7e3095c351fd28ae079d2a52c6d6a776802ca6945  publish/04-cascade/cascade-exec3/test_fx_controller.mjs
NOX_EOF
while IFS=' ' read -r hash path; do
  test -f "$src/$path" && test ! -L "$src/$path" || exit 78
  mkdir -p -- "$(dirname -- "$path")"
  cp -- "$src/$path" "$path"
done < pins
sha256sum --strict --check --quiet pins
node=$(type -P node || type -P nodejs || :)
if [ -z "$node" ]; then
  test "$(uname -m)" = x86_64 || exit 71
  df -Pk "$tmp" | awk 'NR==2 {exit !($4 >= 262144)}' || exit 72
  name=node-v22.23.5-linux-x64
  curl -fsS --proto '=https' --tlsv1.2 --connect-timeout 10 --max-time 100 --max-filesize 65000000 -o node.txz "https://nodejs.org/dist/v22.23.5/$name.tar.xz" || exit 73
  printf '%s  %s\n' cdeb8670a0c81f51b4dc4ac61919f9b1ad917b304bf8221eb939570663d240f8 node.txz | sha256sum --strict --check --quiet || exit 74
  tar -xJf node.txz "$name/bin/node" || exit 75
  node="$tmp/$name/bin/node"
fi
mkdir home
timeout 15s env -i HOME="$tmp/home" PATH=/usr/local/bin:/usr/bin:/bin "$node" --version || exit 76
bad=0
(cd publish/03-memory/life-exec3 && timeout 30s env -i HOME="$tmp/home" PATH=/usr/local/bin:/usr/bin:/bin "$node" --test test_brain.mjs) > "$tmp/life.log" 2>&1 || bad=$((bad+1))
(cd publish/04-cascade/cascade-exec3 && timeout 30s env -i HOME="$tmp/home" PATH=/usr/local/bin:/usr/bin:/bin "$node" test_fx_controller.mjs) > "$tmp/fx.log" 2>&1 || bad=$((bad+2))
printf 'NOX_NODE_TEST_EXIT_MASK=%s\n' "$bad"
exit "$bad"
