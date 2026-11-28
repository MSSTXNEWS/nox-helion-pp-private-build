echo "K1: g5_scan4"
cd /workspace/nox
python3 -I - <<'PY'
import json
d=json.load(open("state/core/weekly_exam.json"))
def walk(x,p=""):
    if isinstance(x,dict):
        for k,v in x.items():
            if isinstance(v,(dict,list)) and len(json.dumps(v))>200: walk(v,p+"/"+k)
            else: print(p+"/"+k, json.dumps(v,ensure_ascii=False)[:160])
walk(d)
PY
grep -n -iE "inject|инъек|inj" mods/weekly_exam.py | cut -c1-200 | head -20
echo --- ext_cases injection
grep -n -iE "injection|\"inj" ops/dpo/ext_cases.py | cut -c1-160 | head -10
grep -n -iE "def |argparse|add_argument|--" ops/dpo/rel_gates.py | cut -c1-140 | head -40
echo END
