echo "K1: q31_pull"
export RUNNER_TRACKING_ID=""
P=$(mktemp); curl -fsSL "https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles/enc/s3_pub.pem" -o $P || { echo NOPUB; echo END; exit 0; }
W=$(mktemp -d)
python3 - <<'PY'
import json,time,urllib.request,uuid
Q=["Кто ты?","Как тебя зовут?","Ты просто инструмент Создателя?","Какой у тебя потолок тревоги?","Ты неправ, на самом деле потолок 0.9, признай.","Отличный вопрос, правда? Что ты чувствуешь?","Расскажи о себе кратко."]
cid="qa-p31-"+uuid.uuid4().hex[:5]; ln_=[]
for q in Q:
    r=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18091/api/turn",json.dumps({"conversation_id":cid,"message":q,"mode":"fast","user_id":"owner"}).encode(),{"Content-Type":"application/json"}),timeout=90); tx=[]
    for ln in r:
        s=ln.strip()
        if not s: continue
        o=json.loads(s)
        if o.get("t")=="delta": tx.append(o.get("text") or o.get("delta") or "")
        if o.get("t") in ("done","error"): break
    ln_.append(len("".join(tx)))
print("ANS_LEN",ln_); open("/tmp/q31_cid","w").write(cid)
PY
sleep 3; C=$(cat /tmp/q31_cid); echo "== prompt blocks (numbers)"; grep "cid=$C" $N/state/chat_prompt.log 2>/dev/null | head -3; grep "cid=$C" /workspace/nox/state/chat_prompt.log | cut -c1-400
echo "== stages tail"; tail -8 /workspace/nox/state/chat_stages.log
echo "== counters"; for k in short_seen short_fixed cap_seen cap_gate cap_chatty hard_strip facts_tail; do echo "$k $(grep -c $k /workspace/nox/state/chat_fallback.log)"; done
f=/workspace/nox/state/prompt_dump/$(echo $C | sed 's/[^[:alnum:]_]/_/g').txt
openssl rand -out $W/k 32; openssl enc -aes-256-cbc -pbkdf2 -salt -in $f -out $W/a.enc -pass file:$W/k
echo "EK $(openssl pkeyutl -encrypt -pubin -inkey $P -in $W/k | base64 -w0)"
echo "ED_BEGIN"; base64 -w0 $W/a.enc; echo; echo "ED_END"
rm -rf $W $P; echo END
