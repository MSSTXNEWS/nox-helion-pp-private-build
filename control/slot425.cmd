set -eu
umask 077
r=/workspace/nox
checkout=$r/control_repo
ready=$checkout/publish/09-ops/exec3-wave4/runtime_reuse
stage=$r/staging/exec3-wave1-integrated-v1
verify=$checkout/publish/09-ops/exec3-api-acceptance/verify_stage.py
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
for f in "$ready/run_fixture.py" "$ready/ready.sha256" "$verify"; do
  test -f "$f" && test ! -L "$f" || exit 78
  cp -- "$f" .
done
sha256sum --strict --check --quiet <<'NOX_FIXTURE_PINS'
71784306e55efdd5156b24d76624d06432f7739f565826b4bee8962419f7570e  run_fixture.py
27a40ec119f3f925b5a73c0d7c05f9b825883aa927c68f0ef2b28b167cee79e6  ready.sha256
16fc214f29719e2faba49a6cc893add0a8f37c4453f42c2af7eea61318cb87ed  verify_stage.py
NOX_FIXTURE_PINS
timeout 35s python3 -IB verify_stage.py --stage "$stage"
mkdir src home
while IFS=' ' read -r hash file; do
  case "$file" in ''|*/*|*..*) exit 78;; *.py) ;; *) exit 78;; esac
  original=$checkout/deploy/razum/$file
  test -f "$original" && test ! -L "$original" || exit 78
  cp -- "$original" "src/$file"
done < ready.sha256
(cd src && sha256sum --strict --check --quiet ../ready.sha256)
for file in razum_service.py nox_owner_guard.py nox_world_board.py life_http.py life_runtime.py; do
  test -f "$stage/candidate/deploy/razum/$file" && test ! -L "$stage/candidate/deploy/razum/$file" || exit 78
  cp -- "$stage/candidate/deploy/razum/$file" "src/$file"
done
fixture=$checkout/publish/09-ops/exec3-wave5
cat > fixture.sha256 <<'NOX_FIXTURE_W5'
c96763f5da12eaf911294f0c9ea3ab39ee4fcaf6d60fac5e13fc45181c3dd82c  full_stack_fixture/exact_runtime_test.py
897f9f40f6579635e9689a85d51e001a398bba9fbd0d8d4bc018247779a6fbe7  harness/candidate_fixture_harness.py
502d0483e60af370b961bcb0b32f1f0285a0f13e9e604f804594eb7b33ced40f  harness/candidate_stream_accept.py
7758df99971ecde2996327b333f409101b69bd19225b4d6b77dd9ad15dc78d99  harness/nox_ndjson_acceptance.py
abbbd6861958051301b42a44b0fa460cd4bd2a2d0fc28d59c585e387cd0114ed  harness/model_config.py
NOX_FIXTURE_W5
while IFS=' ' read -r hash file; do
  test -f "$fixture/$file" && test ! -L "$fixture/$file" || exit 78
  mkdir -p -- "$(dirname -- "$file")"
  cp -- "$fixture/$file" "$file"
done < fixture.sha256
sha256sum --strict --check --quiet fixture.sha256
timeout 40s env -i HOME="$tmp/home" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -B full_stack_fixture/exact_runtime_test.py "$tmp/src"
printf '%s
' 'VERIFY exec3_pinned_model_protocol_fixture PASS live_model=false production_changed=false'
