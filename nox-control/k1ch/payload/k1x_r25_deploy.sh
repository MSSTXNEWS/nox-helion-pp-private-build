#!/bin/bash
# деплой web-release (ветка=$1) в webserve: проверки в стейдже, бэкап tar+sha256, оверлей без --delete, 200, авто-откат
export PATH=/workspace/nox/state/k1x_build/node/bin:$PATH
BR=${1:-claude/web-release-20261219-r5}; TAG=$(echo $BR|sed 's/.*-//')
N=/workspace/nox; W=$N/webserve; R=$N/state/lanes_repo; T=$(date +%s); S=$N/state/web_${TAG}_stage_$T; B=$N/state/web_backup_${TAG}_$T.tgz
{ [ -e $N/channel/STOP ] || [ -e /run/nox/STOP ]; } && { echo STOP; exit 0; }
code(){ curl -s -m 8 -o /dev/null -w %{http_code} "$1"; }
echo "pre :8081=$(code http://127.0.0.1:8081/) 8200=$(code http://127.0.0.1:8200/v1/models)"
git -C $R fetch -q origin $BR || { echo FETCH_FAIL; exit 1; }
EXP0=${2:-}; if [ -n "$EXP0" ]; then CM=$(git -C $R rev-parse --verify -q $EXP0^{commit}) || { echo NO_SUCH_COMMIT; exit 1; }; git -C $R merge-base --is-ancestor $CM FETCH_HEAD || { echo NOT_IN_BRANCH; exit 1; }; else CM=FETCH_HEAD; fi; mkdir -p $S; git -C $R archive $CM | tar -x -C $S; echo "$TAG commit $(git -C $R rev-parse --short $CM) (branch head $(git -C $R rev-parse --short FETCH_HEAD)) files=$(find $S -type f|wc -l)"
EXP=${2:-}; GOT=$(git -C $R rev-parse --short=8 $CM); [ -z "$EXP" ] || case $GOT in $EXP*) ;; *) echo "ABORT_SHA_MISMATCH got=$GOT exp=$EXP"; exit 1;; esac
FREE=$(df -BG --output=avail /workspace | tail -1 | tr -dc 0-9); WSZ=$(du -sBG $W | cut -f1 | tr -dc 0-9); echo "free=${FREE}G webserve=${WSZ}G backups: $(ls -la $N/state/web_backup_*.tgz | awk '{printf "%.1fG ",$5/1e9}')"
[ $((FREE - WSZ)) -ge 22 ] || { echo "ABORT_DISK free-after<22G"; exit 1; }
cd $S; bad=0; for f in $(ls src/*.js src/*/*.js sw.js 2>/dev/null); do node --check $f >/dev/null 2>&1 || { echo "CHECK_FAIL $f"; bad=1; }; done; echo node_check_bad=$bad
[ -f tools/design_check.mjs ] && node tools/design_check.mjs src 2>&1 | tail -c 200
[ -f tools/refs_check.mjs ] && node tools/refs_check.mjs 2>&1 | tail -c 200
node --test tests/*.test.mjs tests/voice/*.mjs > /tmp/nt_$T.log 2>&1; grep -E '^# (tests|pass|fail)' /tmp/nt_$T.log; grep -E '^not ok|^    not ok|^  not ok' /tmp/nt_$T.log | head -8; grep -m3 -B2 -A12 'not ok' /tmp/nt_$T.log | grep -E 'error|message|expected|actual' | head -8; TF=$(grep -E '^# fail' /tmp/nt_$T.log | awk '{print $3}'); [ "${TF:-1}" = 0 ] || { echo ABORT_TESTS_RED fail=$TF; bad=1; }
for s in vendor/SHA256SUMS vendor/vad-web/SHA256SUMS.txt; do [ -f $s ] && (cd $(dirname $s) && sha256sum -c $(basename $s) 2>&1 | grep -vc ': OK' | sed "s|^|sums_bad($s)=|"); done
[ $bad = 0 ] || { echo ABORT_GATE; exit 1; }
tar czf $B -C $(dirname $W) $(basename $W) && echo "backup $B sha256=$(sha256sum $B|cut -c1-64)"
[ -f $W/config.runtime.js ] && cp $W/config.runtime.js /tmp/crj.$T
cp -a $S/. $W/; [ -f /tmp/crj.$T ] && cp /tmp/crj.$T $W/config.runtime.js
sleep 3; a=$(code http://127.0.0.1:8081/); b=$(code http://127.0.0.1:8081/index.html); c=$(code http://127.0.0.1:8081/sw.js)
echo "post :8081 /=$a index=$b sw=$c chat=$(code http://127.0.0.1:8200/v1/models) caddy18091=$(code http://127.0.0.1:18091/) 18092=$(code http://127.0.0.1:18092/)"
if [ "$a" != 200 ] || [ "$b" != 200 ]; then tar xzf $B -C $(dirname $W) && echo ROLLED_BACK; else echo "DEPLOY_OK index_sha16=$(sha256sum $W/index.html|cut -c1-16)"; fi
echo "rollback: tar xzf $B -C $(dirname $W)"
