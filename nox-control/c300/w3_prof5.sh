echo "K1: w3_prof5 (read-only)"; N=/workspace/nox
for f in $N/ops/liska_gates.py $N/ops/kd_stage/liska_gates.py $N/distill_v2/code/liska_gates.py; do [ -e $f ] && echo "$f lines=$(wc -l < $f) md5=$(md5sum < $f | cut -c1-8) link=$(readlink $f) reset=$(grep -c 'def reset' $f)"; done
md5sum $N/ops/kd_stage/liska_gates.py | cut -c1-8
find $N -name fidelity_test.py -not -path "*/node_modules/*" 2>/dev/null | while read f; do echo "$f lines=$(wc -l < $f) md5=$(md5sum < $f | cut -c1-8) thr=$(grep -cE 'Thread|urllib|requests' $f)"; done
find $N -name fidelity_cases.py -not -path "*/node_modules/*" 2>/dev/null | head -2
find $N -name distill_v2.py -not -path "*/node_modules/*" 2>/dev/null | head -2
cat $N/state/gates_policy.json 2>/dev/null | head -c 300; echo
for f in rel_gates ext_cases mix_data accept_cand; do echo "$f md5=$(md5sum < $N/ops/dpo/$f.py | cut -c1-8)"; done
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader; ls $N/ops/dpo/ab_answers_* | head; ls $N/ops/dpo/*.jsonl | head -20
echo END
