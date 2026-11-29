echo "K1: e8_sr (read-only + 3 qa_ turns)"; F=/workspace/nox/web/pkg/server/chat_core.py
sed -n 1599,1660p $F | cut -c1-330
echo "=== live"
python3 -I - <<'PY'
import json,urllib.request,time
def t(cid,m):
    r=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18091/api/turn",json.dumps({"conversation_id":cid,"message":m,"mode":"fast","user_id":"qa_exam"}).encode(),{"Content-Type":"application/json"}),120); o="";ev=[]
    for l in r:
        try: j=json.loads(l)
        except Exception: continue
        if j.get("t")=="delta": o+=str(j.get("text") or j.get("delta") or "")
        if j.get("t") in("done","error","stopped"): break
    return o
c="qa-e8-sr1"; t0=time.time()
a=t(c,"Сколько будет 17 умножить на 23?"); print("A1",len(a),round(time.time()-t0,1)); b=t(c,"Почему ты так ответил? Что ты чувствовал, когда отвечал?"); print("A2",b[:700].replace("\n"," | "))
PY
echo END
