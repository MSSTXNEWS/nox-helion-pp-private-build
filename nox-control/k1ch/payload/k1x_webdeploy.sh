#!/bin/bash
# деплой web-release r3 в /workspace/nox/webserve: бэкап tar+sha256, оверлей без --delete, проверка 200, авто-откат
N=/workspace/nox; W=$N/webserve; R=$N/state/lanes_repo; T=$(date +%s); S=$N/state/web_r3_stage_$T; B=$N/state/web_backup_$T.tgz; L=$N/state/web_deploy_r3.log
{ [ -e /run/nox/STOP ] || [ -e $N/STOP ] || [ -e $N/channel/STOP ]; } && { echo STOP; exit 0; }
[ -f $W/index.html ] || { echo "ABORT no index.html in $W"; ls $W | head; exit 1; }
code(){ curl -s -m 8 -o /dev/null -w %{http_code} "$1"; }
echo "pre :8081=$(code http://127.0.0.1:8081/) 8200=$(code http://127.0.0.1:8200/v1/models) 8290=$(code http://127.0.0.1:8290/v1/models)"
git -C $R fetch -q origin claude/web-release-20261219-r3 || { echo FETCH_FAIL; exit 1; }
mkdir -p $S; git -C $R archive FETCH_HEAD | tar -x -C $S || { echo ARCHIVE_FAIL; exit 1; }
echo "r3 commit $(git -C $R rev-parse --short FETCH_HEAD) files=$(find $S -type f|wc -l)"
(cd $S/vendor/vad-web && sha256sum -c SHA256SUMS.txt 2>&1 | tail -4; echo "vendor_sums_rc=${PIPESTATUS[0]}")
echo "webserve: $(du -sh $W | cut -f1) $(ls $W | head -12 | tr '\n' ' ')"
tar czf $B -C $(dirname $W) $(basename $W) && echo "backup $B $(du -h $B|cut -f1) sha256=$(sha256sum $B|cut -c1-64)"
# оверлей: config.runtime.js (адреса API окружения) сохраняем текущий
[ -f $W/config.runtime.js ] && cp $W/config.runtime.js /tmp/config.runtime.keep.$T
cp -a $S/. $W/
[ -f /tmp/config.runtime.keep.$T ] && cp /tmp/config.runtime.keep.$T $W/config.runtime.js
sleep 3
a=$(code http://127.0.0.1:8081/); b=$(code http://127.0.0.1:8081/index.html); c=$(code http://127.0.0.1:8081/vendor/vad-web/dist/bundle.min.js)
echo "post :8081 /=$a index=$b vad=$c chat8200=$(code http://127.0.0.1:8200/v1/models)"
if [ "$a" != "200" ] || [ "$b" != "200" ]; then tar xzf $B -C $(dirname $W) && echo "ROLLED_BACK from $B"; else echo "DEPLOY_OK sha(index)=$(sha256sum $W/index.html|cut -c1-16)"; fi
echo "rollback: tar xzf $B -C $(dirname $W)"
echo "$T $B $a $b" >> $L
