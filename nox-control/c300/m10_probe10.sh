echo "K1: m10_probe10"
timeout 90 python3 -I - <<'PY'
import json,glob,os,time,re,collections
N="/workspace/nox"; now=time.time()
sn=json.load(open(N+"/state/core/self_now.json")); print("self_now last_talk",sn.get("last_talk"))
U=re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
last={}; pat=collections.Counter(); ex={}
for f in glob.glob(N+"/state/web/web_conv/*.json"):
    mt=os.path.getmtime(f)
    if mt<now-86400*4: continue
    try: d=json.load(open(f))
    except Exception: continue
    cid=os.path.basename(f)[:-5]; u=str(d.get("user")); um=[m for m in d.get("messages",[]) if m.get("role")=="user"]
    if not um: continue
    kind="uuid" if U.match(cid) else re.sub(r"[0-9a-f]{3,}","H",re.sub(r"\d+","N",cid))[:16]
    k=(kind,u[:8]); pat[k]+=len(um); ex[k]=cid[:24]; last[k]=min(last.get(k,1e9),(now-max(float(m.get("ts") or 0) for m in um))/3600)
for k,v in pat.most_common(14): print(k,"user_msgs",v,"last_h_ago",round(last[k],1),ex[k])
PY
echo END
