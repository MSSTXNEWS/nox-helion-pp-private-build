#!/bin/bash
N=/workspace/nox; S=$N/state/k1x_dl; P=$N/state/lanes_repo/nox-control/k1ch/payload; mkdir -p $N/pkg_git $S
df -BG $N | tail -1 | awk '{print "free",$4}'
nohup nice -n 19 ionice -c3 python3 -I $P/k1x_hfdl2.py > $S/hf2_run.log 2>&1 &
nohup nice -n 19 ionice -c3 bash -c '
cd '$N'/pkg_git
for u in https://github.com/jgraph/drawio https://github.com/nicklockwood/earth https://github.com/johnfactotum/foliate-js https://github.com/novnc/noVNC https://github.com/Stellarium/stellarium-web-engine; do
  n=$(basename $u); [ -d $n ] || { timeout 300 git clone -q --depth 1 $u $n 2>&1 | tail -1; }
  [ -d $n/.git ] && printf "%s\t%s\t%s\tlicense=%s\n" $n "$(git -C $n rev-parse --short HEAD)" "$(du -sm $n|cut -f1)MB" "$(ls $n | grep -iE "^licen[sc]e" | head -1)" >> '$S'/git_receipts.tsv || echo "$n CLONE_FAIL" >> '$S'/git_receipts.tsv
done; echo done > '$S'/git_done' > $S/git_run.log 2>&1 &
echo started
