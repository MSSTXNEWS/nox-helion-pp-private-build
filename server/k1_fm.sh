cd /workspace/nox
F=ops/nox_manager/nox_manager_loop.py
grep -n -o -E "_fast_need\([^\"]*\"[a-z_0-9:]+\"" $F | head -30 | grep -o -E "\"[a-z_0-9:]+" | tr '\n' ' '; echo
echo == LOG; grep -h -E "FastBackendHold|fast_[a-z_]+(hold|exit|fail|missing|unbound)|\"reason\": *\"fast_" $(ls -t logs/*manager* logs/nox_manager* state/ops/*manager*/*.log state/foreground_cascade*/* state/cascade*/*.jsonl 2>/dev/null | head -8) 2>/dev/null | tail -5 | cut -c1-260
echo == PROC; ps -eo pid,etime,args | grep -E "nox_manager" | grep -v grep | cut -c1-120; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
