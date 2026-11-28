echo "K1: e8_trace (read-only)"; N=/workspace/nox
P=$(ss -ltnp 2>/dev/null | grep ":18091 " | grep -o "pid=[0-9]*" | head -1 | cut -d= -f2); echo "pid=$P"; tr "\0" " " < /proc/$P/cmdline | cut -c1-200; echo; D=$(readlink /proc/$P/cwd); echo "cwd=$D"; F=$(find $D / -maxdepth 4 -name chat_core.py -not -path "/proc/*" -not -path "*/archive/*" -not -path "*bak*" 2>/dev/null | head -3); echo "files: $F"
F=$(echo "$F" | head -1); md5sum $F | cut -c1-8
grep -n "calibration.jsonl\|def _calib\|def _trace\|trace_for\|def self_report\|def _why\|gate_log\|выдуманн\|почему ты\|why_trace\|feeling_log" $F | cut -c1-210 | head -50
echo "--- calib writer"
n=$(grep -n "calibration.jsonl" $F | head -1 | cut -d: -f1); [ -n "$n" ] && sed -n "$((n-25)),$((n+8))p" $F | cut -c1-230
echo END
