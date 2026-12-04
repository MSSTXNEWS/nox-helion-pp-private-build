set -eu
umask 077
r=/workspace/nox
src=$r/control_repo
stage=$r/staging
dest=$stage/exec3-wave2-wave3-offline-v1
test ! -L "$stage" || exit 78
mkdir -p -- "$stage"
test ! -e "$dest" && test ! -L "$dest" || exit 79
tmp=$(mktemp -d "$stage/.exec3-wave-XXXXXXXX")
trap 'if [ -n "$tmp" ]; then rm -rf -- "$tmp"; fi' EXIT
cd "$tmp"
cat > pins <<'NOX_STAGE_423'
87a590e3fa22e94d4001a81484e9cbd426846904a483e00c86d1d603bef322b2  publish/09-ops/exec3-wave2/README.md
899a8ae23472a8ce9d3c83839a657f5e10c12b800f7012f5da0a23d6aef37902  publish/09-ops/exec3-wave2/api_patch/api_accept.py
045b3089dacdcf3576c9256c30710c2d7588441bae7cb770b8c0b64df492fe49  publish/09-ops/exec3-wave2/api_patch/test_api_accept.py
aaa5cab63ead80ed80957b2f9ef84bf5144d5bc196233457d5f002d4b4bfca8a  publish/09-ops/exec3-wave2/cascade_016_provenance.py
bd6ed44b77fb8885b2ae5fe29bda4f605d3b7898260caac27e65e3a9dc8b7f6e  publish/09-ops/exec3-wave2/life_017.md
75be5e660668f923ecf8c056f91ffb5922c1c3e7077bdb861f62b9dfa3f1b985  publish/09-ops/exec3-wave2/life_017.py
665d5fc70f737554288c9db666ee9cfd25255926a6e40363fc1b69ccafb0eed0  publish/09-ops/exec3-wave2/life_017_test.py
2ea966494b5e6477974f4e90a27a258f23cf81074d46b23801a59e094588a88e  publish/09-ops/exec3-wave2/life_025.md
1b1f630f0e6c6eec9360527b733fd044886e021e14ebde9c2f347786ca1c0411  publish/09-ops/exec3-wave2/life_025.py
c8d2708b58d6da562e1cfbffddad1fdd59485641084180725f5612ed519090f5  publish/09-ops/exec3-wave2/selfwork_008.py
6a932a2e23f4499dccdd4d4b8ae49d040925e503580e5cd168fffb4b582745ae  publish/09-ops/exec3-wave2/test_cascade_016_provenance.py
02c0d4260d261fd32ea6332d17325753bcfa9f7d4f33469831ecf99087cbd8fe  publish/09-ops/exec3-wave2/test_life_025.py
cc1dd60b3d12b98c8cea2fda3ea9953775d859fda629de04cccf41db8c6985f7  publish/09-ops/exec3-wave2/test_selfwork_008.py
a09ce7b8fab9c04a1ba75fdd9e325ad907018cfb7393935cc6d4de3dde7b60a8  publish/09-ops/exec3-wave3/README.md
9dd85ae970e9f1b0ca6ecc3d23226f2fb8485025de66c896d92026ee86ab0588  publish/09-ops/exec3-wave3/cascade006/README.md
d0c76b4ce149d56ab5afe56878eacd5f2082e8e793799989e87d5e7df1ef4ede  publish/09-ops/exec3-wave3/cascade006/engine_budget.py
67c01a3e6d7ed54949e512dbe404da2219453e7cdde33d49fcf34b760cc0878a  publish/09-ops/exec3-wave3/cascade006/test_engine_budget.py
54bca548f939c72f9d0bed529a49e19ff861144109ffda68bd933118d3dc0069  publish/09-ops/exec3-wave3/combank/README.md
09f79690575663cbb2e29888cfdba9847fd3c66868e1c5eeb9154bc119cc5456  publish/09-ops/exec3-wave3/combank/combank.py
158e6db92c8f5b0d891135f71fcc73d8895dd49aa210193b0bb1ac1ba88a9098  publish/09-ops/exec3-wave3/combank/test_combank.py
582b04a57ae8f9b87a41c9087cbbc1f055ccf62160300a896871e2f041cd3201  publish/09-ops/exec3-wave3/progress-107.json
1e5b75d33217d03f12a4b41dddfc4c7ace0830bfecd808007fde3070fac404b0  publish/09-ops/exec3-wave3/receipt/NOX_RECEIPT_ROUTER.md
f2a68bcff01eb17f3ed0fc0a3c019c7195d25cbd887bd0ba9a041fa2b30321b6  publish/09-ops/exec3-wave3/receipt/nox_control_poll.py
104e64f74a356e1e68d505a219fed8d811da4d2e359cf350f51269fb859fd53e  publish/09-ops/exec3-wave3/receipt/nox_receipt_router.py
4adcc739d75242a3790b892bdba7e6fa7306682bd38aac8e5b3ae2310388061b  publish/09-ops/exec3-wave3/receipt/test_receipt_freshness.py
84ba0403b8bb0a3d55a3c6d5a4417425b73f650d59a10b53a5ff0d1d8a7b91f4  publish/09-ops/exec3-wave3/stream/nox_ndjson_acceptance.py
5b55b940e3df1674e394d4e33fc2090b0ee5f1fa8651e94ad646738f535208fa  publish/09-ops/exec3-wave3/stream/test_nox_ndjson_acceptance.py
179430c7a41f6d4cf991ea88f43b198c65f1e8062033cdc99f7577da3c87704b  publish/09-ops/exec3-wave3/verifier/README.md
3a4260cf213e93c8c184a5ff5b8bfc542b7fa8739cd70a22eb2dde70388e7848  publish/09-ops/exec3-wave3/verifier/test_verifier_boundary.py
f5667b9e4e5668df7feb59906f78993ea5722be9436704971aa319ea8f745e09  publish/09-ops/exec3-wave3/verifier/verifier_boundary.py
NOX_STAGE_423
while IFS=' ' read -r hash file; do
  test -f "$src/$file" && test ! -L "$src/$file" || exit 78
  mkdir -p -- "$(dirname -- "$file")"
  cp -- "$src/$file" "$file"
done < pins
sha256sum --strict --check --quiet pins || exit 78
mkdir home
w2=publish/09-ops/exec3-wave2
w3=publish/09-ops/exec3-wave3
check() {
  report=$1; folder=$2; shift 2
  if (cd "$tmp/$folder" && timeout 45s env -i HOME="$tmp/home" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -B -m unittest -q "$@") >"$tmp/$report.log" 2>&1; then
    printf 'VERIFY %s PASS\n' "$report"
  else
    printf 'VERIFY %s FAIL\n' "$report"
    exit 80
  fi
}
check wave2_modules "$w2" test_selfwork_008 test_cascade_016_provenance life_017_test test_life_025
check wave2_api "$w2/api_patch" test_api_accept
check wave3_cascade006 "$w3/cascade006" test_engine_budget
check wave3_combank "$w3/combank" test_combank
check wave3_receipt "$w3/receipt" test_receipt_freshness
check wave3_stream "$w3/stream" test_nox_ndjson_acceptance
check wave3_verifier "$w3/verifier" test_verifier_boundary
rm -f -- ./*.log
printf '%s\n' OFFLINE_TESTED_ONLY > acceptance
mv -T --no-clobber "$tmp" "$dest"
test ! -e "$tmp" || exit 79
tmp=
printf '%s\n' 'VERIFY exec3_wave2_wave3_offline_test PASS production_changed=false live_api_exercised=false'
