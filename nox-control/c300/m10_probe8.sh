echo "K1: m10_probe8"
P=$(pgrep -f "k1_m10_dep2.sh" | head -3); echo "pids=$P"
for p in $P; do ps -o pid,ppid,stat,etime,args --ppid $p | cut -c1-200; done
ps -ef --forest | grep -B1 -A4 "m10_dep2" | grep -v grep | cut -c1-200 | head -20
cat /tmp/m10d/after.txt | cut -c1-300
echo END
