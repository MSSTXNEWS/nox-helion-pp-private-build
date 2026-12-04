set -eu
umask 077
src=/workspace/nox/control_repo
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir "$tmp/home"
cat > "$tmp/PINNED" <<'NOX_STAGE_PINS'
e3710ff93a53b925c566dcbf4412482bba122636d6788f87cdecfd2a11ef34c5  publish/01-backend/backend-exec3/README.md
cd5db2a23503b11702fd88ab9ffa90cacda64913b35b6181865a5a3c2ed098f4  publish/01-backend/backend-exec3/nox_owner_guard.py
f5d3ca9dff38ce16be9f5eca2bc6e44a21e2a3ee529d6bcb12abe2bba71aa266  publish/01-backend/backend-exec3/nox_world_board.py
f70166a2a0290e99b06dd9bd2e50c28a70968804c7f5c81b3c39a76b72e2f42c  publish/01-backend/backend-exec3/razum_service.patch
2696c1d9b2cd2ccbaac142f1be23a55d879f4664ff12b88c54755fb5af3f864f  publish/01-backend/backend-exec3/test_backend_exec3.py
8c5940686ce5ea84fe02b487fe8e2836020d6721fb3dfc89418b2971b9c688ac  publish/03-memory/life-exec3/README.md
ce51a290598c9f23dc465eb530dd7a0d5ee611fdb3a2be1c8467572ba9ebc9f5  publish/03-memory/life-exec3/brain_bus.mjs
54788d7342956cd013836b523f84779bc07565bcc9ec3b392eaabb54f71dbf75  publish/03-memory/life-exec3/copy_lint.mjs
77811460155c6c3f6597cbd08be821e3342dcd22d4720a99090986bd9c7255ce  publish/03-memory/life-exec3/coverage.json
b64d3e0c9b739f35676fe01108709b00fb0b2077f089faa4de117af5ae41cbc6  publish/03-memory/life-exec3/life_runtime.py
f07125d61dd043999d710baf1904cd1e3fd76dd1cd724a537d745941bb9adaf3  publish/03-memory/life-exec3/test_brain.mjs
df0ce0c811f43a04b232b74dd3bdfe18c76f86c029546478af50f0cdb6713710  publish/03-memory/life-exec3/test_life_runtime.py
de760f0c3b6e896e70ae735776c9c63716a725f7095fb99154f0b2f9dc3e4b30  publish/04-cascade/cascade-exec3/budget.py
e86d4c8e7cf07d648baa88720632632269ab0885d96e0f6afcfa60d433904e20  publish/04-cascade/cascade-exec3/fx_controller.mjs
14acd07c6f7ebb86927550c831703f1d06c3808d61f1fa76527cdef6ec4bd654  publish/04-cascade/cascade-exec3/holder_gate.py
d1b95e0e96d400d0702d8e481b084cc764e674574ef30457a07690fe0eebfc65  publish/04-cascade/cascade-exec3/status.json
e0cbf9f42eec472359a21f77bbd65d5d93f51c64a04a3c84ebdedc8593a07bef  publish/04-cascade/cascade-exec3/test_budget.py
16d1b78fc8de8447ba9db4f7e3095c351fd28ae079d2a52c6d6a776802ca6945  publish/04-cascade/cascade-exec3/test_fx_controller.mjs
7c51e6d069088b673451e6746de97c31da11e6f38a21339371ab93fa55ad735f  publish/04-cascade/cascade-exec3/test_holder_gate.py
2dc693d6a5f9fb3f21ab03c914697598f5a8dd2d893fc2779a68c5c8101e32df  publish/08-tests/selfwork-exec3/README.md
43bf2abed5aa6e3e033af8836418c02fa57f87badd67ff1415f3c7af18a05388  publish/08-tests/selfwork-exec3/contracts.py
63e32d3502da259fe2a6bad07cd68e822a9b405f2fab21fe7bdab91ac7569417  publish/08-tests/selfwork-exec3/inventory.json
9e7a7d041ff1149768e1540ca92a3670b994f1433b01369f5043aff023e5e074  publish/08-tests/selfwork-exec3/test_contracts.py
1cce8c556e71d998893cbc34c38fe86f052e9746592f51a3a43942579ace4e59  publish/09-ops/ops-exec3/ops_browser.py
32b06eb7457987b96db84c7816692066ce015919ae842355316818a303288645  publish/09-ops/ops-exec3/ops_core.py
3d56e0bcb3a7236db04ab7747285a042c4dd1fa51be2f42beaa1e9edbe5bf49a  publish/09-ops/ops-exec3/ops_mission.py
38f4635fac971bc6a22857d785ede360d72a2d14749a411cc59755c94f74d84a  publish/09-ops/ops-exec3/test_ops_browser.py
2a5452a5bc086ad891fbbc5523737860c175e2c806c572d13e73c18b8f53d028  publish/09-ops/ops-exec3/test_ops_core.py
6e702fef46ac323e338a37faa39a087a4fb177e52abaa246d259509a6d0d8fec  publish/09-ops/ops-exec3/test_ops_mission.py
726a5dd5e12df4f81ad4096d2fb6bee17761b4374682cdbdae1323a2581b10f7  publish/10-docs/exec3-wave1.json
NOX_STAGE_PINS
while IFS=' ' read -r hash path; do
  test -f "$src/$path" && test ! -L "$src/$path" || exit 78
  mkdir -p -- "$tmp/$(dirname -- "$path")"
  cp -- "$src/$path" "$tmp/$path"
done < "$tmp/PINNED"
cd "$tmp"
sha256sum --strict --check --quiet PINNED
echo 'VERIFY pinned_checkout PASS'
bad=0
run() {
  local name=$1 dir=$2 code exe
  shift 2
  exe=$(type -P "$1" || :)
  shift
  if [ -z "$exe" ]; then
    printf 'VERIFY %s NOT_RUN missing_runtime\n' "$name"
    bad=1
    return 0
  fi
  if (cd "$tmp/publish/$dir" && timeout 25s env -i HOME="$tmp/home" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 TZ=UTC "$exe" "$@") >"$tmp/$name.log" 2>&1 ; then
    printf 'VERIFY %s PASS\n' "$name"
  else
    code=$?
    printf 'VERIFY %s FAIL rc=%s\n' "$name" "$code"
    bad=1
  fi
}
run backend 01-backend/backend-exec3 python3 -B -m unittest discover -v
run life_python 03-memory/life-exec3 python3 -B -m unittest discover -v
run life_node 03-memory/life-exec3 node --test test_brain.mjs
run cascade_budget 04-cascade/cascade-exec3 python3 -B test_budget.py
run cascade_holder 04-cascade/cascade-exec3 python3 -B test_holder_gate.py
run cascade_fx 04-cascade/cascade-exec3 node test_fx_controller.mjs
run selfwork 08-tests/selfwork-exec3 python3 -B -m unittest discover -v
run ops 09-ops/ops-exec3 python3 -B -m unittest discover -v
printf 'WAVE1_ISOLATED_EXIT=%s\n' "$bad"
exit "$bad"
