echo "K1: v9_measure"
PY=/workspace/nox/voice/venv/bin/python
cat > /tmp/v9_m.py <<'PY'
import json,time,urllib.request,threading,base64,struct,sys,uuid,wave,io
import numpy as np
V="http://127.0.0.1:18797"
def post(p,b,t=60,ct="application/json"):
    return urllib.request.urlopen(urllib.request.Request(V+p,b,{"Content-Type":ct}),timeout=t).read()
def tts(text):
    w=wave.open(io.BytesIO(post("/tts",json.dumps({"text":text}).encode())))
    pcm=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype("float32"); sr=w.getframerate()
    n=int(len(pcm)*16000/sr); return np.interp(np.linspace(0,len(pcm)-1,n),np.arange(len(pcm)),pcm).astype("<i2").tobytes()
Q=["Привет, как у тебя дела сегодня?","Расскажи коротко, что такое протокол TCP.","Сколько будет двенадцать умножить на двенадцать?","Какая сегодня погода обычно бывает осенью?","Спасибо, это было понятно и полезно."]
R=[]
for rnd in range(2):
  for q in Q:
    cid="qa_v9_"+uuid.uuid4().hex[:6]; pcm=tts(q); ev=[]; stop=[False]
    def poll():
        a=0
        while not stop[0]:
            try: o=json.loads(urllib.request.urlopen(f"{V}/voice/events?cid={cid}&after={a}",timeout=20).read())
            except Exception: continue
            for e in o["events"]: e["_t"]=time.time(); ev.append(e)
            a=o["next"]
    # init mic
    post(f"/voice/mic?cid={cid}&user=owner",b"\0"*1024)
    th=threading.Thread(target=poll,daemon=True); th.start()
    fr=pcm+b"\0"*(1024-len(pcm)%1024)
    t_end=None; t_eou=None; t_next=time.time()
    frames=[fr[i:i+1024] for i in range(0,len(fr),1024)]+[b"\0"*1024]*40
    ns=len(fr)//1024
    for i,f in enumerate(frames):
        o=json.loads(post(f"/voice/mic?cid={cid}&user=owner",f))
        if i==ns-1: t_end=time.time()
        if o.get("eou") and t_eou is None: t_eou=time.time(); break
        t_next+=0.032; time.sleep(max(0,t_next-time.time()))
    t_speech_end_real=t_end
    time.sleep(12); stop[0]=True
    def first(pred):
        for e in ev:
            if pred(e): return e["_t"]
    ts=first(lambda e:e["t"]=="stt"); td=first(lambda e:e["t"]=="delta")
    tf=first(lambda e:e["t"]=="audio" and e.get("filler")); ta=first(lambda e:e["t"]=="audio" and not e.get("filler"))
    stt=[e for e in ev if e["t"]=="stt"]; dn=[e for e in ev if e["t"]=="done"]
    r={"q":q[:20],"eou_after_speech":t_eou and round(t_eou-t_end,2),"stt_ms":stt and stt[0]["ms"],"stt_ev":ts and round(ts-t_eou,2),"filler":tf and round(tf-t_eou,2),
       "delta1":td and round(td-t_eou,2),"audio1":ta and round(ta-t_eou,2),"audio1_from_speech_end":ta and round(ta-t_end,2),"done":dn and dn[0].get("first_audio_s"),"txt":(stt[0]["text"][:30] if stt else None)}
    R.append(r); print(json.dumps(r,ensure_ascii=False))
def med(k):
    x=sorted(r[k] for r in R if r.get(k) is not None); return x and x[len(x)//2]
print("MED",{k:med(k) for k in ("eou_after_speech","stt_ev","delta1","audio1","audio1_from_speech_end")})
PY
$PY -I /tmp/v9_m.py 2>&1 | tail -20
echo "== tts first phrase (cold cache texts)"
cat > /tmp/v9_t.py <<'PY'
import time,urllib.request,json
for t in ["Конечно, давай разберёмся вместе.","Привет! Рад тебя слышать, у меня всё хорошо.","Протокол TCP обеспечивает надёжную передачу данных между двумя узлами сети."]:
    for _ in range(2):
        t0=time.time(); urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18797/tts",json.dumps({"text":t+" "*_}).encode(),{"Content-Type":"application/json"}),timeout=30).read(); print("tts",len(t),round(time.time()-t0,3))
PY
$PY -I /tmp/v9_t.py
echo "== stt direct"
tail -5 /workspace/nox/svc/logs/stt.log | cut -c1-250
