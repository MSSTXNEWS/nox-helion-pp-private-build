echo "K1: e8_trace (read-only)"
F=$(grep -rl "calibration.jsonl" /workspace /opt --include=*.py 2>/dev/null | grep -v -E "bak|archive|ece_calc|weekly_exam" | head -5); echo "files: $F"
for f in $F; do echo "== $f $(md5sum < $f | cut -c1-8)"; grep -n "calibration.jsonl\|def _trace\|def self_report\|def _why\|gate_log\|выдуманн\|why_trace\|feeling_log\|почему ты" $f | cut -c1-220 | head -30; n=$(grep -n "calibration.jsonl" $f | head -1 | cut -d: -f1); sed -n "$((n-22)),$((n+6))p" $f | cut -c1-230; done
echo END
