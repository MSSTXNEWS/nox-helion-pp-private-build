cd /workspace/nox
supervisorctl status nox_model_manager nox_web_server 2>&1
echo "notrunning: $(supervisorctl status | grep -vc RUNNING)"
cat web/site/rz/health.json; echo
curl -s -N -m 70 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -H 'Origin: http://127.0.0.1:8091' -d '{"conversation_id":"qa-rv4","message":"Почему лёд плавает в воде? Два предложения.","mode":"instant","length":"normal"}' | python3 -c 'import sys,json,time
t=time.time();tx="";rv=""
for l in sys.stdin:
    try: j=json.loads(l)
    except Exception: continue
    k=j.get("t")
    if k=="delta": tx+=j.get("text","")
    if k in ("revision","error"): rv=str(j.get("reason") or j.get("message"));tx=j.get("text",tx)
print("total",round(time.time()-t,1),"rv",rv);print(tx[:200].replace("\n"," "))'
grep -o '"enabled": *[a-z]*' config/foreground_cascade.v1.json
grep -o '"queue": *[0-9]*, *"drafts": *[0-9]*' web/site/rz/metrics.json
