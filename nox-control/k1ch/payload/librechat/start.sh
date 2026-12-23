#!/bin/bash
# NOX LibreChat trial: start (localhost only, manual start, no autostart)
D=/workspace/nox/staging/librechat
[ "${CLEAN:-}" = 1 ] || exec env -i CLEAN=1 HOME=$D/home PATH=$D/node/bin:/usr/bin:/bin bash "$0"
A=$(free -g | awk '/^Mem:/{print $7}'); S=$(df -BG --output=avail /workspace | tail -1 | tr -dc 0-9)
[ $A -ge 12 ] && [ $S -ge 23 ] || { echo "ABORT ram=${A}GiB ssd=${S}GiB below reserve"; exit 3; }
if ! curl -s -m2 -o /dev/null http://127.0.0.1:3080/; then
  ss -ltn | grep -q '127.0.0.1:3080 ' && { echo "ABORT port 3080 busy"; exit 4; }
  nice -n 19 $D/mongo/mongod --dbpath $D/data/db --bind_ip $D/run/mongo.sock --port 27117 --wiredTigerCacheSizeGB 0.5 \
    --setParameter diagnosticDataCollectionEnabled=false --fork --logpath $D/logs/mongod.log --pidfilepath $D/run/mongod.pid >/dev/null \
    || echo "mongod not started (already running?)"
  cd $D/app || exit 1
  setsid nohup nice -n 19 $D/node/bin/node --max-old-space-size=1024 api/server/index.js >> $D/logs/app.log 2>&1 < /dev/null &
  echo $! > $D/run/app.pid
else echo "already running"; fi
