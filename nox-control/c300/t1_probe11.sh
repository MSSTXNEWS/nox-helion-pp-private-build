echo "K1: t1_probe11"
D=/workspace/nox/ops/dpo; N=/workspace/nox
grep -n -o -E "train_dpo.py.{0,160}" $D/char_cycle.sh | cut -c1-230
grep -n -E "mix_v2|DATA=" $D/char_cycle.sh | cut -c1-200
echo "md5 cc=$(md5sum < $D/char_cycle.sh | cut -c1-8) td=$(md5sum < $D/train_dpo.py | cut -c1-8) lines_cc=$(wc -l < $D/char_cycle.sh)"
ls -t $D/char_cycle.sh.bak* | head -4
pgrep -af 'char_cycle|train_dpo|rel_gates' | cut -c1-120
ls -la --time-style=+%H:%M $N/state/p3/ 2>/dev/null | awk '{print $6,$7}' | tail -12
grep -a -E "^[0-9:]+ char_cycle" $D/*.log $N/logs/*.log 2>/dev/null | tail -8 | cut -c1-180
cat $D/dpo_report.json 2>/dev/null | python3 -c "import json,sys;r=json.load(sys.stdin);print({k:r[k] for k in r if k in('steps','sec','loss','peak_vram_mib','pairs','t')})"
echo END
