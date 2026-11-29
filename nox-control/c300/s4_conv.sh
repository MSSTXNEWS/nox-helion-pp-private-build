echo "K1: s4_conv"
python3 - <<'PY'
import glob,json,os,time,statistics as S,collections
fs=[f for f in glob.glob("/workspace/nox/**/web_conv/*.json",recursive=True)]
print("files",len(fs),"dir",os.path.dirname(fs[0]) if fs else None)
now=time.time(); R=collections.defaultdict(list)
for f in fs:
    if now-os.path.getmtime(f)>86400: continue
    try: m=json.load(open(f)).get("messages",[])
    except Exception: continue
    for a,b in zip(m,m[1:]):
        if a.get("role")=="user" and b.get("role")=="assistant" and b.get("status")=="done":
            dt=b["ts"]-a["ts"]
            if 0<dt<120: R[(b.get("backend"),os.path.basename(f).startswith("qa-"))].append((dt,len(b.get("content") or "")))
def st(v):
    v=sorted(v); return "n=%d med=%.2f p25=%.2f p75=%.2f p90=%.2f"%(len(v),v[len(v)//2],v[len(v)//4],v[int(len(v)*.75)],v[int(len(v)*.9)-1]) if len(v)>3 else "n=%d"%len(v)
for k,v in sorted(R.items(),key=lambda x:str(x[0])):
    t=[x[0] for x in v]; c=[x[1] for x in v]; print("backend=%s qa=%s total_s %s  chars_med=%d  s_per_100ch=%.2f"%(k[0],k[1],st(t),S.median(c),100*sum(t)/max(1,sum(c))))
    sh=[x[0] for x in v if x[1]<200]; 
    if len(sh)>3: print("   short(<200ch)",st(sh))
PY
echo END
