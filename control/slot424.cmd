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
timeout 30s env -i HOME="$tmp/home" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -B run_fixture.py
printf '%s\n' 'VERIFY exec3_full_process_fixture PASS live_model=false production_changed=false'
