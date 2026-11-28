echo "K1: m10_probe6"
python3 - <<'PY'
import json,glob,os,time,collections,re
N="/workspace/nox"; now=time.time(); c=collections.Counter(); ex={}
for f in glob.glob(N+"/state/web/web_conv/*.json"):
    if os.path.getmtime(f)<now-86400*5: continue
    try: d=json.load(open(f))
    except Exception: continue
    b=os.path.basename(f)[:-5]; pat=re.sub(r"[0-9a-f]{4,}","H",re.sub(r"\d+","N",b))[:22]
    n=sum(1 for m in d.get("messages",[]) if m.get("role")=="user")
    k=(pat,str(d.get("user"))[:8]); c[k]+=n; ex.setdefault(k,b[:30])
for k,v in c.most_common(25): print(k,v,ex[k])
PY
echo END
