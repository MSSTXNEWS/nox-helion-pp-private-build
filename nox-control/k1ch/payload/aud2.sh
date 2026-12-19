#!/bin/bash
cd /workspace/nox
for p in nox_swarm_247 nox_swarm_100ch nox_247_watchdog nox_gem_bridge nox_sleep_daemon; do
 echo "=== $p"; grep -E "^command=" /etc/supervisor/conf.d/$p.conf | cut -c1-200
 f=$(grep -E "^command=" /etc/supervisor/conf.d/$p.conf | grep -o "[^ ]*\.py" | head -1); [ -f "$f" ] || f=/workspace/nox/$f
 if [ -f "$f" ]; then echo "file $f lines=$(wc -l <$f)"
  echo "-- doc:"; head -12 $f | cut -c1-160
  echo "-- net/exec/write:"; grep -n -E "subprocess|os\.system|requests\.|urlopen|http://|https://|rclone|supervisorctl|open\([^)]*['\"]w|write_text|\.unlink|shutil\.rm|rmtree" $f | head -14 | cut -c1-170
 fi
 echo "-- proc:"; ps -eo pid,pcpu,rss,etime,args | grep -F "$(basename $f 2>/dev/null)" | grep -v grep | head -2 | cut -c1-150
done
