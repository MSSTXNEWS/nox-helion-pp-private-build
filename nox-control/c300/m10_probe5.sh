echo "K1: m10_probe5"
N=/workspace/nox
echo "h8142=$(curl -s -m3 -o /dev/null -w %{http_code} 127.0.0.1:8142/health) h8104=$(curl -s -m3 -o /dev/null -w %{http_code} 127.0.0.1:8104/health)"
curl -s -m3 127.0.0.1:8142/props | head -c 300; echo
python3 - <<'PY'
import json,glob,os,time,collections
N="/workspace/nox"; d0=time.mktime(time.strptime(time.strftime("%F"),"%Y-%m-%d")); print("tz",time.tzname, time.strftime("%F %T"))
c=collections.Counter(); roles=collections.Counter(); ids=collections.Counter()
for f in glob.glob(N+"/state/web/web_conv/*.json"):
    b=os.path.basename(f)
    if os.path.getmtime(f)<d0-86400*6: continue
    try: d=json.load(open(f))
    except Exception: continue
    pre=b[:3]; ids[pre]+=1; c[str(d.get("user"))[:10]]+=1
    for m in d.get("messages",[]): roles[m.get("role")]+=1
print("user field",c.most_common(8)); print("file prefixes",ids.most_common(12)); print("roles",roles)
PY
echo END
