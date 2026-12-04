set -eu
umask 077
r=/workspace/nox
src=$r/control_repo
stage=$r/staging
dest=$stage/exec3-canonical-team-v1
test ! -L "$stage" || exit 78
mkdir -p -- "$stage"
test ! -e "$dest" && test ! -L "$dest" || exit 79
t=$(mktemp -d "$stage/.exec3-team-XXXXXXXX")
trap 'if [ -n "$t" ]; then rm -rf -- "$t"; fi' EXIT
cd "$t"
cat > pins <<'NOX_TEAM_PINS'
ab8feea70fc0c4c021d3de743d47bc1fa4ec941fd9955a35d8222d6468509a42  deploy/razum/selfwork.py
a5ff1637b8eea67c89814341f9c7e7f7cbe91d8c83f7650b6b62d4493f806957  publish/09-ops/nox-fast90/runtime/selfwork_fast90.patch
f5a28e13813064103e0628d795a7f40eee2c46e0d6203ddbd15e50f49901b78c  publish/09-ops/nox-fast90/runtime/nox_fast_runtime.py
d84fdfdf197a2621132d505d80c52a46fba009f7128d227c5e02973540ce9d62  publish/09-ops/nox-fast90/limit/capacity_limit.py
65589c649b626ca8ccacdabac8bcb608e8778896a9d7f7a0ac434de26712a4d9  publish/09-ops/exec3-team/nox_task_team.py
64d635124331e8e9320133f40ce824f1322688c5ff142b9456d211c201e4fbe1  publish/09-ops/exec3-team/test_nox_task_team.py
4f783b2b59a21fcc46a335e21a5b4395aa1dffc901726b5200265184fa9f312b  publish/09-ops/exec3-team/test_selfwork_team_integration.py
3db7e2932944559da0924c36fc100fb15a76c788d3a955a4accc64ccf6c23bea  publish/09-ops/exec3-team/selfwork_team.patch
503fc28288477e3b985df8135de646420f53cf304b5a72ce0ea3f0f4b7372e36  publish/09-ops/exec3-team/fast90_base.sha256
0deb708119fd3f4a51103f602a20069c9713f3fc7ff7d6a44bd17fa67e5b3727  publish/09-ops/exec3-team/README.md
NOX_TEAM_PINS
while IFS=' ' read -r hash file; do
  test -f "$src/$file" && test ! -L "$src/$file" || exit 78
  mkdir -p -- "$(dirname -- "$file")"
  cp -- "$src/$file" "$file"
done < pins
sha256sum --strict -c --quiet pins
fast=publish/09-ops/nox-fast90
team=publish/09-ops/exec3-team
git apply --check "$fast/runtime/selfwork_fast90.patch"
git apply "$fast/runtime/selfwork_fast90.patch"
sha256sum --strict -c --quiet "$team/fast90_base.sha256"
git apply --check "$team/selfwork_team.patch"
git apply "$team/selfwork_team.patch"
cp -- "$team/nox_task_team.py" "$fast/runtime/nox_fast_runtime.py" "$fast/limit/capacity_limit.py" deploy/razum/
mkdir home
(cd "$team" && timeout 15s env -i HOME="$t/home" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -B -m unittest -q test_nox_task_team)
(cd "$team" && timeout 15s env -i HOME="$t/home" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -B test_selfwork_team_integration.py "$t/deploy/razum/selfwork.py")
printf '%s\n' 'fixture_roles_only=true production_changed=false' > acceptance
mv -T --no-clobber "$t" "$dest"
test ! -e "$t" || exit 79
t=
printf '%s\n' 'VERIFY EXEC3_TEAM_STAGING PASS production_changed=false live_inference=false'
