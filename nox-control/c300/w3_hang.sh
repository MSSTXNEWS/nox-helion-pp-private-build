echo "K1: w3_hang (read-only, numbers only)"; N=/workspace/nox; D=$N/ops/dpo; now=$(date +%s)
echo "now=$(date -u +%T)"
for p in $(pgrep -f 'train_dpo.py|char_cycle.sh'); do echo "pid=$p stat=$(awk '{print $3}' /proc/$p/stat) cpu_s=$(awk '{print int(($14+$15)/100)}' /proc/$p/stat) rss_mb=$(awk '/VmRSS/{print int($2/1024)}' /proc/$p/status) wchan=$(cat /proc/$p/wchan 2>/dev/null) etime=$(ps -o etime= -p $p | tr -d ' ') cmd=$(tr '\0' ' ' </proc/$p/cmdline | cut -c1-40)"; done
echo "gpu: $(nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader) procs=$(nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader | tr '\n' ';')"
for i in 1 2 3; do echo "util$i=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits)"; sleep 2; done
age(){ echo $(( now - $(stat -c %Y $1 2>/dev/null || echo 0) )); }
echo "LIVE_TURN_exists=$([ -e $N/agent/LIVE_TURN ] && echo 1 || echo 0) age=$(age $N/agent/LIVE_TURN) chat_hold_age=$(age $N/state/orch/chat_hold)"
echo "run7_age=$(age $D/run7.log) size=$(stat -c %s $D/run7.log)"; tail -c 600 $D/run7.log | tr '\r' '\n' | tail -3 | cut -c1-200
ls -la --time-style=+%T $N/state/p3/ 2>/dev/null | grep -E "dpo_|abort|char" | awk '{print $6,$7}'
ls -t $N/distill_v2/ckpt_keep | head -3; ls -la --time-style=+%F_%T $N/ops/dpo/char_cycle*.log $N/state/*char* 2>/dev/null | awk '{print $6,$7}' | head
echo "tb=$(grep -c 'Traceback' $D/run7.log) load=$(cut -d' ' -f1-3 /proc/loadavg) free_gb=$(df --output=avail -BG $N | tail -1)"
echo END
