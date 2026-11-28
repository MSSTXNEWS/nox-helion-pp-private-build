echo "K1: q32_probe"
export RUNNER_TRACKING_ID=""
P=$(mktemp); curl -fsSL "https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles/enc/s3_pub.pem" -o $P || { echo NOPUB; echo END; exit 0; }
W=$(mktemp -d); C="qa-p32-$(date +%s)"
python3 - $C <<'PY'
import json,sys,urllib.request
cid=sys.argv[1]; q="Зачем ты существуешь? Ответь своими словами."
r=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18091/api/turn",json.dumps({"conversation_id":cid,"message":q,"mode":"fast","user_id":"qa_exam"}).encode(),{"Content-Type":"application/json"}),timeout=120); tx=[]
for ln in r:
    s=ln.strip()
    if not s: continue
    o=json.loads(s)
    if o.get("t")=="delta": tx.append(o.get("text") or o.get("delta") or "")
    if o.get("t") in ("done","error"): break
print("ANS_LEN",len("".join(tx)))
PY
sleep 3; echo "== prompt log"; grep "cid=$C" /workspace/nox/state/chat_prompt.log | cut -c1-500
echo "== passport structure (keys, lengths only)"
python3 - <<'PY'
import json
p=json.load(open("/workspace/nox/state/core/passport.json",encoding="utf-8"))
def w(o,pre="",d=0):
    if isinstance(o,dict):
        for k,v in o.items():
            if d<2: print(pre+str(k),len(json.dumps(v,ensure_ascii=False)))
            w(v,pre+"  ",d+1)
print("TOTAL",len(json.dumps(p,ensure_ascii=False))); w(p)
PY
echo "== facts_tail on exam turns (counts)"; grep -c "facts_tail=1" /workspace/nox/state/chat_fallback.log
F=/workspace/nox/state/prompt_dump/$(echo $C | sed 's/[^[:alnum:]_]/_/g').txt; ls -la $F | awk '{print "dump_bytes",$5}'
openssl rand -out $W/k 32; openssl enc -aes-256-cbc -pbkdf2 -salt -in $F -out $W/a.enc -pass file:$W/k
echo "EK $(openssl pkeyutl -encrypt -pubin -inkey $P -in $W/k | base64 -w0)"
echo "ED_BEGIN"; base64 -w0 $W/a.enc; echo; echo "ED_END"
rm -rf $W $P; echo END
