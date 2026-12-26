#!/bin/bash
# Выкладка веба «Резонанс» в web/site/rz: копия -> выкладка -> проверка -> откат при сбое. Службы не трогает.
set -e
cd /workspace/nox
R=state/lanes_repo
df -h /workspace | tail -1
B=state/rz_bak_$(date +%y%m%d-%H%M%S)
cp -a web/site/rz "$B"; echo "копия: $B"
git -C $R fetch -q --depth=1 origin +claude/rz-web:refs/remotes/cl/rz
git -C $R log -1 --format='версия %h' refs/remotes/cl/rz
git -C $R archive refs/remotes/cl/rz | tar -x -C web/site/rz
bad=0
for u in index.html sw.js src/router.js src/apps-map.js src/pages/app.js apps/catalog/index.html apps/photo/index.html apps/whiteboard/index.html apps/notes/index.html apps/sheets/index.html apps/pdf/index.html apps/code/index.html; do
  c=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8091/web/rz/$u); echo "$u $c"; [ "$c" = 200 ] || bad=1; done
if [ $bad = 1 ]; then cp -a "$B"/. web/site/rz/; echo "СБОЙ: откат из $B"; exit 1; fi
echo ГОТОВО
