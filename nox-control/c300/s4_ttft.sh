echo "K1: s4_ttft"
N=/workspace/nox
echo "h8104=$(curl -s -m 5 -o /dev/null -w %{http_code} http://127.0.0.1:8104/health) vram=$(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | tr -d ' ')"
for p in $(pgrep -f llama-server); do a=$(ps -o args= -p $p); echo "ls port=$(echo "$a" | grep -oE -- '--port [0-9]+') flags=$(echo "$a" | grep -oE -- '(-np|--parallel|-c|--ctx-size|-ub|-b|--cache-reuse|--cache-type-k|--cache-type-v|-fa|--flash-attn|--n-cpu-moe|-ngl|--slot-save-path|--spec[a-z-]*|-md|--draft[a-z-]*|--threads|-t) ?[^ -][^ ]*' | tr '\n' ' ')"; done
curl -s -m 3 http://127.0.0.1:8104/props | python3 -c "import sys,json;d=json.load(sys.stdin);print('props',{k:d.get(k) for k in ('total_slots','build_info')})" 2>/dev/null
curl -s -m 3 http://127.0.0.1:8104/slots | python3 -c "import sys,json;[print('slot',x.get('id'),'n_ctx',x.get('n_ctx'),'proc',x.get('is_processing')) for x in json.load(sys.stdin)]" 2>/dev/null
for pt in 8141 8142; do echo "small$pt=$(curl -s -m 3 -o /dev/null -w %{http_code} http://127.0.0.1:$pt/health)"; done
curl -s -m 3 http://127.0.0.1:8104/slots | head -c 300; echo
cat > /tmp/s4_t.py <<'PY'
import json,time,urllib.request,uuid
T=["Привет!","Как дела?","Спасибо, понял.","Сколько будет 12*12?","Столица Франции?","Ты сегодня в настроении?","Что скажешь про дождь?","Назови цвет неба.","Какой сегодня день недели?","Кратко: что такое TCP?"]
res=[];agg={}
for rnd in (1,):
  for i,q in enumerate(T,1):
    cid="qa-s4-"+uuid.uuid4().hex[:5]; t0=time.time(); ev=[]; first=None; end=None
    try:
        r=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18091/api/turn",json.dumps({"conversation_id":cid,"message":q,"mode":"fast","user_id":"owner"}).encode(),{"Content-Type":"application/json"}),timeout=35)
        for ln in r:
            s=ln.strip()
            if not s: continue
            o=json.loads(s); t=o.get("t"); dt=time.time()-t0
            if t=="delta":
                if first is None: first=dt; ev.append(("delta1",round(dt,2)))
                last=dt
            else: ev.append((t+(":"+str(o.get("stage") or o.get("name") or o.get("k") or "") if t in("stage","meta") else ""),round(dt,2)))
            if t in("done","error"): end=dt; break
    except Exception as e: end=-1
    res.append((first,end)); print("Q%02d ttft=%s total=%s ev=%s"%(i,first and round(first,2),end and round(end,2),ev))
    time.sleep(1)
f=sorted(x[0] for x in res if x[0]); e=sorted(x[1] for x in res if x[1])
print("MED ttft=%.2f total=%.2f  p90 ttft=%.2f total=%.2f"%(f[len(f)//2],e[len(e)//2],f[int(len(f)*.9)-1],e[int(len(e)*.9)-1]))
PY
timeout 200 python3 /tmp/s4_t.py
echo "--- 8104 conns by proc"; ss -tnp 2>/dev/null | grep ':8104 ' | grep -oE 'users:\(\("[^"]+"' | sort | uniq -c
curl -s -m 3 http://127.0.0.1:8104/slots | python3 -c "import sys,json;[print('slot',x['id'],'proc',x['is_processing'],'task',x.get('id_task'),'nprompt',x.get('n_prompt_tokens'),'dec',(x.get('next_token') or [{}])[0].get('n_decoded')) for x in json.load(sys.stdin)]" 2>/dev/null
curl -s -m 3 http://127.0.0.1:8104/metrics | grep -E 'tokens_predicted_seconds_total|tokens_predicted_total|prompt_tokens_seconds|predicted_tokens_seconds|requests_processing|requests_deferred' | grep -v '^#'
echo "--- chat_fast.log tail"; tail -n 40 $N/state/chat_fast.log | cut -c1-160
ls $N/state/*.off 2>/dev/null | xargs -n1 basename | tr '\n' ' '; echo
echo "--- trace files"; ls -t $N/state/*trace* $N/state/chat/*trace* 2>/dev/null | head -3
echo END
