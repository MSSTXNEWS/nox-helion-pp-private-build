echo "K1: w3_prof (read-only, timestamps only)"; N=/workspace/nox; D=$N/ops/dpo
echo "cc_tail:"; tail -12 $D/char_cycle.log 2>/dev/null | cut -c1-160; ls -t $D/*.log | head -5
f=$(grep -l 'ext+A/B генерация' $(ls -t $D/*.log) 2>/dev/null | head -1); echo "log=$f"
grep -E "^[0-9:]{8} (ворота|ext|A/B|АБС|ОТНОС|ответы)" $f | tail -60 | cut -c1-150
echo "ab_files:"; ls -la --time-style=+%F_%T $D/ab_answers_*.json $N/distill_v2/gates/*.json 2>/dev/null | tail -12 | awk '{print $5,$6,$7}'
nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader; pgrep -fa 'rel_gates|train_dpo|char_cycle' | cut -c1-100
echo "judge:"; curl -s -m 3 -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8300/health
echo END
