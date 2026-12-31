# Загрузка Uni-Merge 9B в /workspace/zor-9b (по слову владельца 31.12). Только скачивание, службы не трогает.
D=/workspace/zor-9b; mkdir -p $D && cd $D || exit 1
cat > get.py <<'PY'
import json,os,subprocess,hashlib,shutil,urllib.request as u
def tree(r): return json.load(u.urlopen(f"https://huggingface.co/api/models/{r}/tree/main",timeout=60))
def get(r,f,d):
    os.makedirs(d,exist_ok=True); p=os.path.join(d,f["path"])
    if not (os.path.exists(p) and os.path.getsize(p)==f["size"]):
        subprocess.run(["curl","-fL","--retry","20","--retry-delay","10","-C","-","-sS","-o",p,f"https://huggingface.co/{r}/resolve/main/{f['path']}"],check=True)
    if "lfs" in f:
        h=hashlib.sha256()
        with open(p,"rb") as x:
            for b in iter(lambda:x.read(1<<22),b""): h.update(b)
        assert h.hexdigest()==f["lfs"]["oid"],"sha256 "+p
    print("OK",p,f["size"],flush=True)
G="mradermacher/Uni-Merge-Qwen3.5-9B-DomainMix-16in1-i1-GGUF"
for f in tree(G):
    if f["path"].endswith("i1-Q3_K_S.gguf"): get(G,f,"gguf")
B="inclusionAI/Uni-Merge-Qwen3.5-9B-DomainMix-16in1"
fs=[f for f in tree(B) if f["type"]=="file"]
need=sum(f["size"] for f in fs)
if shutil.disk_usage(".").free < need+15e9: print("SKIP BF16: мало места, нужно",need)
else:
    for f in fs: get(B,f,"bf16")
print("DONE",flush=True)
PY
df -h /workspace | tail -1
if pgrep -f "python3 -I get.py" >/dev/null; then echo already; else setsid nohup python3 -I get.py > dl.log 2>&1 < /dev/null & fi
sleep 100; tail -5 dl.log; du -sh gguf bf16 2>/dev/null
