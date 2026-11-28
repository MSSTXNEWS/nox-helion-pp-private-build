echo "K1: q32_scan"
export RUNNER_TRACKING_ID=""
python3 - <<'PY'
import re,statistics as S,collections
L=open("/workspace/nox/state/chat_stages.log").read().splitlines()[-600:]
def pc(a,p): a=sorted(a); return round(a[min(len(a)-1,int(len(a)*p))],2) if a else None
cnt=collections.Counter(); gen=[];tot=[];st=collections.defaultdict(list);ch=[]
for l in L:
    if l.startswith("path=chatty"): cnt["chatty"]+=1; continue
    m=re.search(r"gen=([\d.]+)",l); t=re.search(r"total=([\d.]+)",l)
    if not m: continue
    cnt["early" if l.startswith("early=1") else "gate"]+=1
    gen.append(float(m.group(1)))
    if t: tot.append(float(t.group(1)))
    for k,v in re.findall(r"(gate_\w+)=([\d.]+)",l): st[k].append(float(v))
print("paths",dict(cnt)); print("gen med/p95",pc(gen,.5),pc(gen,.95),"total med/p95",pc(tot,.5),pc(tot,.95))
for k,v in st.items(): print(k,"n",len(v),"med",pc(v,.5),"p95",pc(v,.95),"sum_share",round(sum(v)/max(1,sum(tot)),2))
PY
echo "== recall/slots"; grep -c "" /workspace/nox/state/chat_gate.log; tail -300 /workspace/nox/state/chat_gate.log | grep -c "note=nojudge"
echo "== slots"; curl -s -m 5 http://127.0.0.1:8104/slots | python3 -c "import json,sys;d=json.load(sys.stdin);print([(s['id'],s.get('n_ctx'),s.get('is_processing')) for s in d])"
echo "== body cmd"; ps -eo args | grep -m1 "[l]lama-server.*8104" | grep -o "\-\-parallel [0-9]*\|-np [0-9]*\|-c [0-9]*\|--cache-reuse [0-9]*\|-ub [0-9]*"
echo END
