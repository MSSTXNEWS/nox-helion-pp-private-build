cd /workspace/nox
C=config/foreground_cascade.v1.json; B=config/foreground_cascade.v1.json.before-owner-20261225
[ -f $B ] || cp -p $C $B
sed -i 's/"enabled": false/"enabled": true/' $C; grep -o '"enabled": *[a-z]*' $C
cat > /tmp/nox_t.py <<'P'
import sys,json,time
t0=time.time(); text=""; first=None; st=[]; done=None; other=[]
for l in sys.stdin:
    try: j=json.loads(l)
    except Exception: other.append(l.strip()[:200]); continue
    k=j.get("t") or j.get("type")
    if k=="delta": first=first or round(time.time()-t0,1); text+=j.get("text","")
    elif k=="revision": text=j.get("text",""); st.append("revision:"+str(j.get("reason")))
    elif k=="stage": st.append(str(j.get("code") or j.get("text"))[:40])
    elif k=="meta" and j.get("backend"): st.append("backend="+j["backend"])
    elif k in("done","error"): done=j
ok=bool(done) and done.get("status")=="done" and len(text)>40 and "Не уверен в этом" not in text
print("first",first,"total",round(time.time()-t0,1),"ok",ok)
print("stages",st[:14]); print("done",json.dumps({x:done.get(x) for x in("status","backend","levels","fallback","error")} if done else other[:2],ensure_ascii=False)[:400]); print("text",text[:300].replace("\n"," "))
open("/tmp/nox_t.ok","w").write("1" if ok or (len(text)>40 and bool(done) and done.get("status")=="done") else "0")
P
rm -f /tmp/nox_t.ok
curl -s -N -m 170 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -H 'Origin: http://127.0.0.1:8091' -d '{"conversation_id":"qa-on1","message":"Объясни подробно, чем атом отличается от молекулы, и приведи два примера каждого.","mode":"auto","length":"normal"}' | python3 /tmp/nox_t.py
if [ "$(cat /tmp/nox_t.ok 2>/dev/null)" != "1" ]; then cp -p $B $C; echo ROLLED_BACK; else echo KEPT_ON; fi
grep -o '"enabled": *[a-z]*' $C
echo == ROOT; grep -n -E "p (==|in) \(?['\"]/['\"]|index\.html|SITE *=|WEB_DIR|ui/static" web/pkg/server/web_server.py | head -12 | cut -c1-200
ls -la web/site | head -20
