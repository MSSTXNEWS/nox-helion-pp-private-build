echo "K1: w3_prof2 (read-only)"; N=/workspace/nox; D=$N/ops/dpo
grep -nE "^[0-9:]{8} " $D/relgates_run3.log | cut -c1-170 | head -40
echo ---run7; grep -nE "^[0-9:]{8} (ворота|ext|A/B|АБС|ОТНОС|ответы)|char_cycle" $D/run7.log | tail -30 | cut -c1-170
echo ---cc; ls -la --time-style=+%F_%T $D/char_cycle*.log $D/*.log | awk '{print $5,$6,$7}' | tail -12
echo ---judge; P=$(pgrep -f '8300' | head -3); for p in $P; do tr '\0' ' ' </proc/$p/cmdline | cut -c1-160; echo; done
J=$(grep -rl '"/judge"\|/judge' $N/ops $N/mods 2>/dev/null --include=*.py | head -3); echo "judge_src=$J"
echo ---train; tail -3 $D/run7.log | cut -c1-200; cat $N/state/orch/*.log 2>/dev/null | tail -0
nproc; uptime
echo END
