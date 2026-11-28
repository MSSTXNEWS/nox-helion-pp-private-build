echo "K1: o2_rec6"; export RUNNER_TRACKING_ID=""
N=/workspace/nox
echo "flags: sandbox_off=$([ -e $N/state/chat_sandbox.off ] && echo 1 || echo 0)"; grep -n "_task_cmd\|def _sandbox_code" $N/web/pkg/server/chat_core.py | head -3
sed -n '/^def _sandbox_code/,/^def _seccomp/p' $N/web/pkg/server/chat_core.py | head -10 | cut -c1-260
python3 -I - <<'PY'
import json,urllib.request,time,uuid
for msg in ("/py print(2+2)","/py print(sum(range(10)))"):
    ev=[]
    try:
        r=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18091/api/turn",json.dumps({"conversation_id":"qa-hands-probe-"+uuid.uuid4().hex[:4],"message":msg,"mode":"fast","user_id":"owner"}).encode(),{"Content-Type":"application/json"}),timeout=60)
        for l in r:
            l=l.strip()
            if not l: continue
            o=json.loads(l); ev.append((o.get("t"),o.get("code"),str(o.get("text") or "")[:30] if o.get("t") in ("stage","sandbox","level") else len(str(o.get("text") or o.get("delta") or ""))))
            if o.get("t") in ("done","error"): break
    except Exception as e: ev.append(("EXC",type(e).__name__))
    print(repr(msg[:14]),ev[:8])
PY
echo END
