# только чтение: что отвечает на ход и живы ли модели
for p in 8104 8122 5930 6020 8190; do
python3 - $p <<'PY'
import json,sys,time,urllib.request as u
p=sys.argv[1]; b="http://127.0.0.1:"+p
try:
  m=json.load(u.urlopen(b+"/v1/models",timeout=5))["data"][0]["id"]; t=time.time()
  r=json.load(u.urlopen(u.Request(b+"/v1/chat/completions",json.dumps({"model":m,"max_tokens":60,"chat_template_kwargs":{"enable_thinking":False},"messages":[{"role":"user","content":"Кто ты? Ответь одним предложением по-русски."}]}).encode(),{"Content-Type":"application/json"}),timeout=40))
  print(p,m[-40:],f"{time.time()-t:.1f}s",r["choices"][0]["message"].get("content","")[:120].replace("\n"," "))
except Exception as e: print(p,"ОШИБКА",repr(e)[:120])
PY
done
F=$(ls /workspace/nox/web/pkg/server/web_server.py /workspace/nox/web/server/web_server.py 2>/dev/null | head -1); echo "== $F"
grep -nE "8104|8122|5930|6020|8190|fast8104|def .*(route|backend|turn|cascade)|full_cascade_bound" $F | head -40 | cut -c1-150
echo "== endpoints"; grep -ohE "\"/(api|live|v7)/[a-zA-Z0-9_/]+\"" $F | sort -u | tr '\n' ' '
echo; nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu --format=csv,noheader; uptime; ls /workspace/nox/state | head -30 | tr '\n' ' '
