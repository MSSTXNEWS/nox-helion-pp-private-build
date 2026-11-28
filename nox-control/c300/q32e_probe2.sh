echo "K1: q32e_probe2"
export RUNNER_TRACKING_ID=""
P=$(mktemp); curl -fsSL "https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles/enc/s3_pub.pem" -o $P || { echo NOPUB; echo END; exit 0; }
W=$(mktemp -d); echo "md5 $(md5sum < /workspace/nox/web/pkg/server/chat_core.py | cut -c1-32)"
python3 - $W/out.json <<'PY'
import json,sys,urllib.request,uuid,re
res=[]
for uid in ("owner",None):
    for q in ("кто ты","привет"):
        cid="zz-urg-"+uuid.uuid4().hex[:5]
        body={"conversation_id":cid,"message":q,"mode":"auto","length":"normal","source":"full"}
        if uid: body["user_id"]=uid
        r=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18091/api/turn",json.dumps(body).encode(),{"Content-Type":"application/json"}),timeout=120); tx=[]; ev={}
        for ln in r:
            s=ln.strip()
            if not s: continue
            o=json.loads(s); ev[o.get("t")]=ev.get(o.get("t"),0)+1
            if o.get("t")=="delta": tx.append(o.get("text") or o.get("delta") or "")
            if o.get("t") in ("done","error"): break
        a="".join(tx); res.append({"uid":uid,"q":q,"cid":cid,"a":a,"ev":ev})
        print("PROBE uid=%s q=%s len=%d qwen=%d emoji=%d help=%d ev=%s cid=%s"%(uid,q,len(a),int(bool(re.search(r"(?i)qwen|alibaba|языковая модель",a))),int(bool(re.search(r"[\U0001F300-\U0001FAFF☀-➿]",a))),int(bool(re.search(r"(?i)чем могу помочь|как я могу помочь|постараюсь помочь",a))),json.dumps(ev),cid))
json.dump(res,open(sys.argv[1],"w"),ensure_ascii=False)
PY
echo "== fast log"; tail -6 /workspace/nox/state/chat_fast.log | cut -c1-200; grep -c "" /workspace/nox/state/chat_fallback.log; tail -5 /workspace/nox/state/chat_fallback.log | cut -c1-120
echo "== stages"; tail -4 /workspace/nox/state/chat_stages.log | cut -c1-160
openssl rand -out $W/k 32; openssl enc -aes-256-cbc -pbkdf2 -salt -in $W/out.json -out $W/a.enc -pass file:$W/k
echo "EK $(openssl pkeyutl -encrypt -pubin -inkey $P -in $W/k | base64 -w0)"
echo "ED_BEGIN"; base64 -w0 $W/a.enc; echo; echo "ED_END"
rm -rf $W $P; echo END
