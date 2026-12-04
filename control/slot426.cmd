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
runner=$checkout/publish/09-ops/exec3-wave6
cat > live.sha256 <<'NOX_LIVE_W6'
800f6707424a76dc69d0cdd0e01c8ae6f761de31d2dc99eb04c654c1cd12da32  live_probe.py
aa20ef4449b7499c5ecc38042a459679b61aaea1b4fb38f92445932a78c7cd8d  resident_preflight.py
897f9f40f6579635e9689a85d51e001a398bba9fbd0d8d4bc018247779a6fbe7  harness/candidate_fixture_harness.py
502d0483e60af370b961bcb0b32f1f0285a0f13e9e604f804594eb7b33ced40f  harness/candidate_stream_accept.py
7758df99971ecde2996327b333f409101b69bd19225b4d6b77dd9ad15dc78d99  harness/nox_ndjson_acceptance.py
abbbd6861958051301b42a44b0fa460cd4bd2a2d0fc28d59c585e387cd0114ed  harness/model_config.py
NOX_LIVE_W6
while IFS=' ' read -r hash file; do
  test -f "$runner/$file" && test ! -L "$runner/$file" || exit 78
  mkdir -p -- "$(dirname -- "$file")"
  cp -- "$runner/$file" "$file"
done < live.sha256
sha256sum --strict --check --quiet live.sha256
timeout 15s env -i HOME="$tmp/home" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -B resident_preflight.py
mkdir -m 700 -- "$tmp/work"
if ! timeout 8s bwrap --ro-bind / / --bind "$tmp" "$tmp" --unshare-user --unshare-pid --die-with-parent --new-session --proc /proc --dev /dev --chdir "$tmp" /bin/true; then
  printf '%s\n' 'VERIFY K1_LIVE NOT_RUN readonly_namespace_unavailable'
  exit 75
fi
timeout 55s bwrap --ro-bind / / --bind "$tmp" "$tmp" --unshare-user --unshare-pid --die-with-parent --new-session --proc /proc --dev /dev --chdir "$tmp" --clearenv --setenv PATH /usr/local/bin:/usr/bin:/bin --setenv HOME "$tmp/home" --setenv TMPDIR "$tmp/work" --setenv LANG C.UTF-8 python3 -B live_probe.py "$tmp/src"
