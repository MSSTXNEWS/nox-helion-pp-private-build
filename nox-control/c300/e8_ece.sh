echo "K1: e8_ece (read-only)"; N=/workspace/nox
grep -n "calibration.jsonl\|def _calib\|def _self_report\|gate_log\|detector\|выдуман" $N/mods/chat_core.py | cut -c1-200 | head -40
grep -rln "calibration.jsonl" $N/mods $N/ops 2>/dev/null | grep -v "\.bak" | head
python3 -I - <<'PY'
import json,math,random
P="/workspace/nox/state/mind/calibration.jsonl"; R=[]
for l in open(P):
    try: R.append(json.loads(l))
    except Exception: pass
print("rows",len(R)); 
from collections import Counter
print("keys",Counter(tuple(sorted(r.keys())) for r in R).most_common(4))
print("by",Counter(r.get("by") for r in R),"qa",Counter(r.get("qa") for r in R),"ok",Counter(r.get("ok") for r in R))
def ece(pts,b=10):
    n=len(pts); bk=[[] for _ in range(b)]
    for c,y in pts: bk[min(b-1,int(c*b))].append((c,y))
    return round(sum(len(x)/n*abs(sum(y for _,y in x)/len(x)-sum(c for c,_ in x)/len(x)) for x in bk if x),4)
def g(r,k): 
    v=r.get(k); return v if isinstance(v,(int,float)) and not isinstance(v,bool) else None
for k in ("confidence","conf","p"):
    pts=[(g(r,k),1.0 if r.get("ok") else 0.0) for r in R if g(r,k) is not None and "ok" in r]
    if pts: print(k,"n",len(pts),"ece",ece(pts),"mean_conf",round(sum(c for c,_ in pts)/len(pts),3),"acc",round(sum(y for _,y in pts)/len(pts),3))
for lab,flt in (("qa",lambda r:r.get("qa")),("real",lambda r:not r.get("qa")),("local",lambda r:r.get("by")=="local")):
    pts=[(g(r,"confidence"),1.0 if r.get("ok") else 0.0) for r in R if flt(r) and g(r,"confidence") is not None and "ok" in r]
    if pts: print(lab,"n",len(pts),"ece",ece(pts),"acc",round(sum(y for _,y in pts)/len(pts),3))
# калибровка: Platt и изотоника на 70/30
pts=[(g(r,"confidence"),1.0 if r.get("ok") else 0.0) for r in R if g(r,"confidence") is not None and "ok" in r]
random.seed(1); res=[]
for rep in range(20):
    random.shuffle(pts); k=int(len(pts)*.7); tr,te=pts[:k],pts[k:]
    # изотоника (PAV)
    s=sorted(tr); bl=[[c,y,1] for c,y in s]
    i=0
    st=[]
    for c,y in s:
        st.append([y,1,c])
        while len(st)>1 and st[-2][0]/st[-2][1]>st[-1][0]/st[-1][1]:
            a=st.pop(); b=st.pop(); st.append([a[0]+b[0],a[1]+b[1],a[2]])
    xs=[x[2] for x in st]; ys=[x[0]/x[1] for x in st]
    def iso(c):
        j=0
        for t,x in enumerate(xs):
            if x<=c: j=t
        return ys[j]
    # Platt: логистическая по logit(c), GD
    a,b=1.0,0.0
    L=lambda c:math.log(max(c,1e-3)/max(1-c,1e-3))
    for _ in range(400):
        ga=gb=0
        for c,y in tr:
            p=1/(1+math.exp(-(a*L(c)+b))); ga+=(p-y)*L(c); gb+=(p-y)
        a-=0.05*ga/len(tr); b-=0.05*gb/len(tr)
    pl=lambda c:1/(1+math.exp(-(a*L(c)+b)))
    res.append((ece(te),ece([(iso(c),y) for c,y in te]),ece([(pl(c),y) for c,y in te])))
m=lambda i:round(sum(r[i] for r in res)/len(res),4)
print("holdout30 ece raw/iso/platt",m(0),m(1),m(2),"platt a,b",round(a,2),round(b,2))
print("bins"); 
b=[[] for _ in range(10)]
for c,y in pts: b[min(9,int(c*10))].append((c,y))
for i,x in enumerate(b):
    if x: print(i,len(x),round(sum(c for c,_ in x)/len(x),3),round(sum(y for _,y in x)/len(x),3))
PY
echo END
