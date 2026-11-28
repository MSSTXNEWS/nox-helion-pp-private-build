echo "K1: dpprof (read-only, identifiers only)"; N=/workspace/nox
L=$(find $N -name liska_gates.py -not -path "*/node_modules/*" 2>/dev/null | head -1); echo "path=$L"; FT=$(find $N -name fidelity_test.py 2>/dev/null | head -1); echo "ft_idents: $(grep -oE "[A-Za-z_]*(Pool|Thread|parallel|batch|judge)[A-Za-z_0-9]*" $FT | sort | uniq -c | sort -rn | head -8 | tr "\n" " ")"
echo "idents: $(grep -oE '[A-Za-z_]*(batch|BATCH|BS|bsz|n_par|slots|chunk)[A-Za-z_0-9]*' $L | sort | uniq -c | sort -rn | head -15 | tr '\n' ' ')"
echo "gen_calls: $(grep -c 'generate(' $L) lines=$(wc -l < $L) drive=$(grep -c 'def drive' $L)"
echo "env: $(grep -oE 'environ.get\("[A-Z_0-9]+"' $L | sort -u | tr '\n' ' ')"
for f in $(ls -t $N/ops/dpo/*.log $N/ops/dpo/logs/*gate* 2>/dev/null | head -40); do grep -l 'ОТНОСИТЕЛЬНЫЕ ВОРОТА\|report_for\|ext+A/B' $f 2>/dev/null; done | head -3
f=$(grep -l 'ext+A/B генерация' $(ls -t $N/ops/dpo/*.log 2>/dev/null | head -30) 2>/dev/null | head -1); echo "log=$f"
[ -n "$f" ] && grep -E "^[0-9:]{8} " $f | cut -c1-90 | head -40
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
