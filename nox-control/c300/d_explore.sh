echo "K1: d_explore"
N=/workspace/nox; D=$N/ops/dpo
cd $D; ls -l --time-style=+%m%d-%H:%M dpo*.jsonl relgates_*.json hold* 2>/dev/null | awk '{print $5,$6,$7}' | head -60
for f in dpo*.jsonl; do echo "$f $(wc -l <$f)"; done
ls -l $N/distill_v2/hold_frozen_v*.jsonl* $N/state/hold_frozen*.json 2>/dev/null | awk '{print $5,$9}'
ls -d /home/claude/brain/wave3_pairs $N/brain/wave3_pairs $N/ops/dpo/wave3_pairs 2>&1 | head; find / -maxdepth 5 -name 'wave3_pairs*' 2>/dev/null | head
tail -5 $D/run7.log | cut -c1-300
$N/venv/bin/python -I - <<'PY'
import json,glob,os
for f in sorted(glob.glob("/workspace/nox/ops/dpo/relgates_*.json"), key=os.path.getmtime):
    d=json.load(open(f)); r=d.get("rel",{})
    print(os.path.basename(f), "pass",d.get("pass"), "abs",d.get("abs"), "t",d.get("t"))
    print(" reasons", [x[:160] for x in d.get("reasons",[])])
    print(" drops", r.get("drops"), "newcrit", r.get("new_critical"))
    print(" pooled_base", r.get("pooled_base")); print(" pooled_cand", r.get("pooled_cand"))
    print(" ab", r.get("ab"))
PY
