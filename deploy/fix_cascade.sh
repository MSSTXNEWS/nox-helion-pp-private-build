cd /workspace/nox; PY=venv/bin/python; [ -x "$PY" ]||PY=python3
$PY - <<'P'
import yaml,shutil,time,glob
SW="/workspace/nox/serve/llama-swap.yaml"; shutil.copy(SW,SW+".bak_readd_%d"%int(time.time()))
cfg=yaml.safe_load(open(SW)); m=cfg.setdefault("models",{})
AS="/workspace/nox/ops/advisor_serve.sh"
def one(g):
    r=glob.glob(g); return r[0] if r else None
def E(p,b=None,ctx=16384):
    rb=" --reasoning-budget %d"%b if b else ""
    return {"cmd":"%s --host 127.0.0.1 --port ${PORT} -m %s -c %d --parallel 1 -fa on --jinja%s"%(AS,p,ctx,rb),"proxy":"http://127.0.0.1:${PORT}","ttl":300}
BIG={"adv-opus-35b":("models/big/council/huihui-opus-35b/*.gguf",8192),"adv-glm-47":("models/big/council/glm-4.7-flash/*.gguf",None),"adv-coder-30b":("models/agents/qwen3coder30b/*.gguf",None),"adv-qwen3-30b-a3b":("models/subcores/qwen3-30b-a3b-instruct/*.gguf",4096),"adv-qwq-32b":("models/warm/qwq-32b/*.gguf",8192),"adv-qwen3-32b":("models/warm/qwen3-32b/*.gguf",4096),"ctx-14b-1m":("models/context/qwen25-14b-1m/*.gguf",None)}
n=0
for name,(g,b) in BIG.items():
    p=one(g)
    if p: m[name]=E(p,b); n+=1; print("+ добавил:",name)
    else: print("  нет файла:",name)
for k,v in m.items():
    if isinstance(v,dict):
        if "cmd" in v and "proxy" not in v: v["proxy"]="http://127.0.0.1:${PORT}"
        if "reasoning-budget 0" in v.get("cmd",""): v["cmd"]=v["cmd"].replace("--reasoning-budget 0","--reasoning-budget 4096")
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False)
print("ИТОГО в конфиге:",len(m),"| добавлено крупных:",n)
P
supervisorctl stop nox_llama_swap; pkill -9 -f 'bin/llama-swap'; sleep 5
supervisorctl start nox_llama_swap; sleep 7; supervisorctl status nox_llama_swap
echo "=== swap отдаёт ==="; curl -s -m 10 http://127.0.0.1:8200/v1/models | $PY -c "import sys,json;d=json.load(sys.stdin).get('data',[]);print(len(d),'моделей');[print(' -',x['id']) for x in d]" 2>/dev/null || echo "swap молчит"
