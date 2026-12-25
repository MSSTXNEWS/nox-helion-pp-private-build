#!/bin/bash
# Кладёт «Резонанс» в web/site/rz (новая папка; главная страница и службы не трогаются)
set -e
cd /workspace/nox
R=state/lanes_repo
git -C $R fetch -q --depth=1 origin +claude/rz-web:refs/remotes/cl/rz
mkdir -p web/site/rz
git -C $R archive refs/remotes/cl/rz | tar -x -C web/site/rz
du -sh web/site/rz
for u in index.html src/components/nox-chat.js vendor/deep-chat/deepChat.bundle.js vendor/pics/chat.webp; do
  echo "$u $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8091/web/rz/$u)"; done
git -C $R fetch -q --depth=1 origin +claude/nox-android-apk:refs/remotes/cl/apk || true
rm -f web/site/rz/metrics.stop
git -C $R show refs/remotes/cl/apk:server/rz_metrics.py > state/rz_metrics.py
nohup python3 -I state/rz_metrics.py >/dev/null 2>&1 </dev/null &
sleep 7; cat web/site/rz/metrics.json; echo
rm -f web/site/rz/advisor.stop
git -C $R show refs/remotes/cl/apk:server/nox_advisor.py > state/nox_advisor.py
nohup python3 -I state/nox_advisor.py >state/nox_advisor.log 2>&1 </dev/null &
sleep 40; echo == ADVICE; cat web/site/rz/advice.json; echo; tail -3 state/nox_advisor.log
rm -f web/site/rz/heal.stop
git -C $R show refs/remotes/cl/apk:server/nox_heal.py > state/nox_heal.py
nohup python3 -I state/nox_heal.py >/dev/null 2>&1 </dev/null &
sleep 30; echo == HEALTH; cat web/site/rz/health.json; echo
