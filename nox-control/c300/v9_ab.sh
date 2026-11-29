echo "K1: v9_ab"
N=/workspace/nox; PY=$N/voice/venv/bin/python; D=/tmp/v9ab; mkdir -p $D
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/$REF/nox-control/c300
curl -fsSL $R/voice_service_v9.py -o $D/voice_service_v9.py || exit 1
cp $N/mods/voice_service.py $D/voice_service_v8.py
cp $N/mods/piper_tts.py $D/
cat > $D/stub.py <<'PY'
import json,time,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
D=float(sys.argv[2])
class H(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.0"
    def log_message(self,*a): pass
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0)); self.send_response(200); self.send_header("Content-Type","application/x-ndjson"); self.end_headers()
        time.sleep(D)
        for w in ["Конечно, ","давай разберёмся ","вместе. ","Это займёт ","немного времени."]:
            self.wfile.write((json.dumps({"t":"delta","text":w},ensure_ascii=False)+"\n").encode()); self.wfile.flush(); time.sleep(0.05)
        self.wfile.write(b'{"t":"done"}\n')
ThreadingHTTPServer(("127.0.0.1",int(sys.argv[1])),H).serve_forever()
PY
$PY -I $D/stub.py 18898 0.4 & S=$!
ENVV="NOX_STT=127.0.0.1:8093 NOX_WEB=127.0.0.1:18898 NOX_PIPER_MODEL=$N/voice/ru_RU-dmitri-medium.onnx NOX_PIPER=$N/voice/venv/bin/piper NOX_SILERO=$N/voice/silero_vad.onnx NOX_FILLER_S=9"
env $ENVV NOX_VOICE_PORT=18871 $PY -I $D/voice_service_v8.py & A=$!
env $ENVV NOX_VOICE_PORT=18872 $PY -I $D/voice_service_v9.py & B=$!
sleep 12; curl -s -m3 127.0.0.1:18871/health | cut -c1-120; curl -s -m3 127.0.0.1:18872/health | cut -c1-120
sed -e 's#^V=.*#V="http://127.0.0.1:"+sys.argv[1]#' -e 's#qa_v9_#qa_v9ab_#' /dev/null
cat > $D/m.py <<'PY'
import json,time,urllib.request,threading,uuid,wave,io,sys
import numpy as np
V="http://127.0.0.1:"+sys.argv[1]
def post(p,b,t=60):
    return urllib.request.urlopen(urllib.request.Request(V+p,b,{"Content-Type":"application/json"}),timeout=t).read()
def tts(text):
    w=wave.open(io.BytesIO(post("/tts",json.dumps({"text":text}).encode())))
    pcm=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype("float32"); sr=w.getframerate()
    n=int(len(pcm)*16000/sr); return np.interp(np.linspace(0,len(pcm)-1,n),np.arange(len(pcm)),pcm).astype("<i2").tobytes()
Q=["Привет, как у тебя дела сегодня?","Расскажи коротко, что такое протокол TCP.","Сколько будет двенадцать умножить на двенадцать?","Какая сегодня погода обычно бывает осенью?","Спасибо, это было понятно и полезно."]
R=[]
for rnd in range(2):
  for q in Q:
    cid="qa_v9ab_"+uuid.uuid4().hex[:6]; pcm=tts(q); ev=[]; stop=[False]
    def poll():
        a=0
        while not stop[0]:
            try: o=json.loads(urllib.request.urlopen(f"{V}/voice/events?cid={cid}&after={a}",timeout=20).read())
            except Exception: continue
            for e in o["events"]: e["_t"]=time.time(); ev.append(e)
            a=o["next"]
    post(f"/voice/mic?cid={cid}&user=owner",b"\0"*1024)
    threading.Thread(target=poll,daemon=True).start()
    fr=pcm+b"\0"*(1024-len(pcm)%1024); ns=len(fr)//1024
    frames=[fr[i:i+1024] for i in range(0,len(fr),1024)]+[b"\0"*1024]*40
    t_end=t_eou=None; tn=time.time()
    for i,f in enumerate(frames):
        o=json.loads(post(f"/voice/mic?cid={cid}&user=owner",f))
        if i==ns-1: t_end=time.time()
        if o.get("eou"): t_eou=time.time(); break
        tn+=0.032; time.sleep(max(0,tn-time.time()))
    time.sleep(6); stop[0]=True
    def first(p):
        for e in ev:
            if p(e): return e["_t"]
    ts=first(lambda e:e["t"]=="stt"); ta=first(lambda e:e["t"]=="audio" and not e.get("filler"))
    r={"stt_after_eou":ts and round(ts-t_eou,3),"audio1_after_eou":ta and round(ta-t_eou,3),"audio1_after_speech_end":ta and round(ta-t_end,3)}
    R.append(r)
def med(k):
    x=sorted(r[k] for r in R if r.get(k) is not None); return (x[len(x)//2],len(x)) if x else None
print(sys.argv[1],"MED",{k:med(k) for k in R[0]})
PY
for rep in 1 2; do echo "-- v8 base"; $PY -I $D/m.py 18871; echo "-- v9"; $PY -I $D/m.py 18872; done
kill $A $B $S 2>/dev/null; sleep 1; echo done
