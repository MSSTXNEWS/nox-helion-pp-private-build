set -eu
umask 077
root=/workspace/nox
src=$root/control_repo
staging=$root/staging
dest=$staging/exec3-wave1-integrated-v1
test ! -L "$staging" || exit 78
mkdir -p "$staging"
test ! -e "$dest" && test ! -L "$dest" || exit 79
tmp=$(mktemp -d "$staging/.exec3-build-XXXXXXXX")
trap 'if [ -n "$tmp" ]; then rm -rf -- "$tmp"; fi' EXIT
cd "$tmp"
cat > pins <<'NOX_STAGE_396'
da6856b8a8b67b2b46d83d13cc78ecfce592d0f207b49c8a78bff12bdcf29332  assemble_razum_exec3.py
5a5a2be6a6c059f4b9c11af00741f7a90bbe296809758bcd4bfea4564550b750  baseline/razum_service.py
e3710ff93a53b925c566dcbf4412482bba122636d6788f87cdecfd2a11ef34c5  publish/01-backend/backend-exec3/README.md
cd5db2a23503b11702fd88ab9ffa90cacda64913b35b6181865a5a3c2ed098f4  publish/01-backend/backend-exec3/nox_owner_guard.py
f5d3ca9dff38ce16be9f5eca2bc6e44a21e2a3ee529d6bcb12abe2bba71aa266  publish/01-backend/backend-exec3/nox_world_board.py
f70166a2a0290e99b06dd9bd2e50c28a70968804c7f5c81b3c39a76b72e2f42c  publish/01-backend/backend-exec3/razum_service.patch
21e5640a55e5be28b920952ee81c133d99fc2587658d570662d4bd305c9489b4  publish/01-backend/backend-exec3/razum_service.rebased.patch
2696c1d9b2cd2ccbaac142f1be23a55d879f4664ff12b88c54755fb5af3f864f  publish/01-backend/backend-exec3/test_backend_exec3.py
d5c880fae639d20ead971b1af2914e6c3255766c2b2dd2db21244a01db3885f6  publish/01-backend/backend-exec3/verify_backend_stage.py
889df3b92f6233bba64704dd5ce476b8c021c5be240573962a8fa08b339abd66  publish/03-memory/life-exec3/LIFE_ADAPTER.md
8c5940686ce5ea84fe02b487fe8e2836020d6721fb3dfc89418b2971b9c688ac  publish/03-memory/life-exec3/README.md
ce51a290598c9f23dc465eb530dd7a0d5ee611fdb3a2be1c8467572ba9ebc9f5  publish/03-memory/life-exec3/brain_bus.mjs
54788d7342956cd013836b523f84779bc07565bcc9ec3b392eaabb54f71dbf75  publish/03-memory/life-exec3/copy_lint.mjs
77811460155c6c3f6597cbd08be821e3342dcd22d4720a99090986bd9c7255ce  publish/03-memory/life-exec3/coverage.json
3f9a2be9d62cc95e6103400f45d9a764862ea4f1c4d599ea8f1ab39e4ee2ceb4  publish/03-memory/life-exec3/life_http.py
b64d3e0c9b739f35676fe01108709b00fb0b2077f089faa4de117af5ae41cbc6  publish/03-memory/life-exec3/life_runtime.py
386a0025666ee51f358b72d859e79ab2bd14ca1aac92babd1c274066caea5bc0  publish/03-memory/life-exec3/razum_life_adapter.patch
f07125d61dd043999d710baf1904cd1e3fd76dd1cd724a537d745941bb9adaf3  publish/03-memory/life-exec3/test_brain.mjs
0530e30d8a80b082fa2dbba7e9786411b05d97a21b024a01d0dc18c2d0519ffe  publish/03-memory/life-exec3/test_life_http.py
df0ce0c811f43a04b232b74dd3bdfe18c76f86c029546478af50f0cdb6713710  publish/03-memory/life-exec3/test_life_runtime.py
de760f0c3b6e896e70ae735776c9c63716a725f7095fb99154f0b2f9dc3e4b30  publish/04-cascade/cascade-exec3/budget.py
e86d4c8e7cf07d648baa88720632632269ab0885d96e0f6afcfa60d433904e20  publish/04-cascade/cascade-exec3/fx_controller.mjs
14acd07c6f7ebb86927550c831703f1d06c3808d61f1fa76527cdef6ec4bd654  publish/04-cascade/cascade-exec3/holder_gate.py
94c9148f69c4358a3922ed7c6e749b38bfc0be559cadf23323b0d695f75ff867  publish/04-cascade/cascade-exec3/shadow_admission.md
0901465f2118ef20d7facdf4803d406331d8ace0ec31d7672f9ffb4268ca1aec  publish/04-cascade/cascade-exec3/shadow_admission.py
d1b95e0e96d400d0702d8e481b084cc764e674574ef30457a07690fe0eebfc65  publish/04-cascade/cascade-exec3/status.json
e0cbf9f42eec472359a21f77bbd65d5d93f51c64a04a3c84ebdedc8593a07bef  publish/04-cascade/cascade-exec3/test_budget.py
16d1b78fc8de8447ba9db4f7e3095c351fd28ae079d2a52c6d6a776802ca6945  publish/04-cascade/cascade-exec3/test_fx_controller.mjs
7c51e6d069088b673451e6746de97c31da11e6f38a21339371ab93fa55ad735f  publish/04-cascade/cascade-exec3/test_holder_gate.py
070a09fae988c13ac93a6b4c650c345bf05949021846aefaa7d4a0be1557f712  publish/04-cascade/cascade-exec3/test_shadow_admission.py
2dc693d6a5f9fb3f21ab03c914697598f5a8dd2d893fc2779a68c5c8101e32df  publish/08-tests/selfwork-exec3/README.md
72e36f33e5cf8d4f8eadff4b80e73af1c935664936825ebb8d6f15dafe9282c5  publish/08-tests/selfwork-exec3/STAGING.md
43bf2abed5aa6e3e033af8836418c02fa57f87badd67ff1415f3c7af18a05388  publish/08-tests/selfwork-exec3/contracts.py
63e32d3502da259fe2a6bad07cd68e822a9b405f2fab21fe7bdab91ac7569417  publish/08-tests/selfwork-exec3/inventory.json
8528dd1232fb011bb41f61795a1fdf41832ee8a885c1211b026abad30e61707e  publish/08-tests/selfwork-exec3/staging_snapshot.py
9e7a7d041ff1149768e1540ca92a3670b994f1433b01369f5043aff023e5e074  publish/08-tests/selfwork-exec3/test_contracts.py
223342313add5e055dbcbe4fdbf83a5bc4fb9736e24ba5bb6f79ff6d38405175  publish/08-tests/selfwork-exec3/test_staging_snapshot.py
1cce8c556e71d998893cbc34c38fe86f052e9746592f51a3a43942579ace4e59  publish/09-ops/ops-exec3/ops_browser.py
a4ad7f0cb67dc0dfeed416a4a16c6a3fcf5eec50cbf3391c6df1b6f0a0840b9c  publish/09-ops/ops-exec3/ops_canary.py
32b06eb7457987b96db84c7816692066ce015919ae842355316818a303288645  publish/09-ops/ops-exec3/ops_core.py
3d56e0bcb3a7236db04ab7747285a042c4dd1fa51be2f42beaa1e9edbe5bf49a  publish/09-ops/ops-exec3/ops_mission.py
38f4635fac971bc6a22857d785ede360d72a2d14749a411cc59755c94f74d84a  publish/09-ops/ops-exec3/test_ops_browser.py
dc5b454cbe0d92be72a1d967a6a48311082ba2154fcacfe62813b65cb1ff6ed6  publish/09-ops/ops-exec3/test_ops_canary.py
2a5452a5bc086ad891fbbc5523737860c175e2c806c572d13e73c18b8f53d028  publish/09-ops/ops-exec3/test_ops_core.py
6e702fef46ac323e338a37faa39a087a4fb177e52abaa246d259509a6d0d8fec  publish/09-ops/ops-exec3/test_ops_mission.py
NOX_STAGE_396
while IFS=' ' read -r hash path; do
  case "$path" in
    baseline/razum_service.py) source=deploy/razum/razum_service.py ;;
    assemble_razum_exec3.py) source=publish/09-ops/exec3-integration/assemble_razum_exec3.py ;;
    publish/*) source=$path ;;
    *) exit 78 ;;
  esac
  test -f "$src/$source" && test ! -L "$src/$source" || exit 78
  mkdir -p -- "$(dirname -- "$path")"
  cp -- "$src/$source" "$path"
done < pins
sha256sum --strict --check --quiet pins || exit 78
mkdir home
py=$(type -P python3) || exit 80
check() {
  local name=$1 dir=$2 code=$3
  shift 3
  if (cd "$tmp/$dir" && timeout 30s env -i HOME="$tmp/home" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 "$@") >"$tmp/$name.log" 2>&1; then
    printf 'VERIFY %s PASS\n' "$name"
  else
    printf 'VERIFY %s FAIL\n' "$name"
    exit "$code"
  fi
}
check combined_razum . 81 "$py" -B assemble_razum_exec3.py "$tmp"
check backend publish/01-backend/backend-exec3 82 "$py" -B -m unittest -q test_backend_exec3
check life_python publish/03-memory/life-exec3 83 "$py" -B -m unittest discover -q
check cascade_gpu publish/04-cascade/cascade-exec3 84 "$py" -B test_budget.py
check cascade_holder publish/04-cascade/cascade-exec3 85 "$py" -B test_holder_gate.py
check cascade_shadow publish/04-cascade/cascade-exec3 86 "$py" -B test_shadow_admission.py
check selfwork publish/08-tests/selfwork-exec3 87 "$py" -B -m unittest discover -q
check ops publish/09-ops/ops-exec3 88 "$py" -B -m unittest discover -q
check ops_poller_readonly publish/09-ops/ops-exec3 89 "$py" -B ops_canary.py --root "$root"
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
check life_js publish/03-memory/life-exec3 90 "$node" --test test_brain.mjs
check cascade_js publish/04-cascade/cascade-exec3 91 "$node" test_fx_controller.mjs
if [ -n "${name:-}" ]; then rm -f -- node.txz; rm -rf -- "$name"; fi
rm -f -- ./*.log
printf '%s\n' 'VERIFIED_STAGING_ONLY' > acceptance
mv -T --no-clobber "$tmp" "$dest"
test ! -d "$tmp" || exit 79
tmp=
printf '%s\n' 'VERIFY exec3_installed_staging PASS live_activation=false'
