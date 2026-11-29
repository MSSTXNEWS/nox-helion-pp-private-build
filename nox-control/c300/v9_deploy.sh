echo "K1: v9_deploy"
N=/workspace/nox; F=$N/mods/voice_service.py; B=$N/backup/voice_v9; mkdir -p $B
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/$REF/nox-control/c300
curl -fsSL $R/voice_service_v9.py -o /tmp/vs_v9.py || exit 1
$N/voice/venv/bin/python -I -m py_compile /tmp/vs_v9.py || exit 1
[ "$(md5sum < $F | cut -c1-32)" = "20bc8995037b4392bcf07f12f4c91732" ] || { echo "ABORT: deployed differs from v8 (md5 $(md5sum < $F | cut -c1-32))"; exit 1; }
cp -p $F $B/voice_service.v8.py; echo "backup ok $(md5sum < $B/voice_service.v8.py | cut -c1-8)"
rb(){ cp -p $B/voice_service.v8.py $F; supervisorctl restart nox_voice >/dev/null 2>&1; echo "ROLLED BACK: $1"; exit 1; }
L=$N/logs/nox_voice.log; L0=$(stat -c %s $L); cp /tmp/vs_v9.py $F; supervisorctl restart nox_voice 2>&1 | head -1
ok=0; for i in $(seq 1 20); do sleep 2; h=$(curl -s -m3 127.0.0.1:18797/health); echo "$h" | grep -q '"fix": 4' && { ok=1; break; }; done
[ $ok = 1 ] || rb "health"
echo "health after $((i*2))s: $(echo $h | cut -c1-110)"
cat > /tmp/v9_q.py <<'PY'
import json,time,urllib.request,uuid
V="http://127.0.0.1:18797"
def post(p,b): return urllib.request.urlopen(urllib.request.Request(V+p,b,{"Content-Type":"application/json"}),timeout=30).read()
t0=time.time(); w=post("/tts",json.dumps({"text":"Проверка связи."}).encode()); print("tts_bytes",len(w),round(time.time()-t0,2))
cid="qa_v9_dep_"+uuid.uuid4().hex[:4]
for i in range(30): o=json.loads(post(f"/voice/mic?cid={cid}&user=owner",b"\0"*1024))
print("mic",o)
PY
$N/voice/venv/bin/python -I /tmp/v9_q.py || rb "smoke"
sleep 3; tail -c +$((L0+1)) $L | grep -i "traceback\|SyntaxError\|NameError\|TypeError" | grep -v BrokenPipe | grep -q . && rb "log errors"
echo "DEPLOY OK v9 (откат: cp $B/voice_service.v8.py $F && supervisorctl restart nox_voice)"
