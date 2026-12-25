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
