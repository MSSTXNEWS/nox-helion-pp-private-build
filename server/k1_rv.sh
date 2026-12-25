cd /workspace/nox
cat web/site/rz/health.json; echo
curl -s -N -m 110 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -H 'Origin: http://127.0.0.1:8091' -d '{"conversation_id":"qa-rv1","message":"Чем атом отличается от молекулы?","mode":"instant","length":"normal"}' | python3 -c 'import sys,json,time
t0=time.time();f=None;tx="";rv=""
for l in sys.stdin:
    try: j=json.loads(l)
    except Exception: continue
    k=j.get("t")
    if k=="delta": f=f or round(time.time()-t0,1); tx+=j.get("text","")
    if k=="revision": rv=str(j.get("reason")); tx=j.get("text","")
print("first",f,"total",round(time.time()-t0,1),"revision",rv); print(tx[:200].replace("\n"," "))'
grep -o '"enabled": *[a-z]*' config/foreground_cascade.v1.json
