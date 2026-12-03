import json,os,glob,shutil,threading,queue
R="/workspace/nox"; os.chdir(R); MARGIN=5; WORKERS=10
try:
    import hf_transfer; os.environ["HF_HUB_ENABLE_HF_TRANSFER"]="1"
except Exception: os.environ.pop("HF_HUB_ENABLE_HF_TRANSFER",None)
from huggingface_hub import snapshot_download
m=json.load(open("deploy/model_map.json")) if os.path.exists("deploy/model_map.json") else json.load(open("state/model_map.json"))
Q=queue.Queue()
for e in m:
    if e.get("class")!="disk" or not e.get("repo"): continue
    d=e["path"]
    if glob.glob(d+"/*.gguf") or glob.glob(d+"/*.safetensors") or glob.glob(d+"/*.bin"): continue
    Q.put(e)
def free(): return shutil.disk_usage("/workspace").free/1e9
def worker():
    while True:
        try: e=Q.get_nowait()
        except queue.Empty: return
        if free()<MARGIN: print("стоп: мало места %.1fГБ"%free(),flush=True); return
        inc=[e["include"]] if e.get("include") else None
        ok=False
        for endpoint in ["", "https://hf-mirror.com"]:
            try:
                if endpoint: os.environ["HF_ENDPOINT"]=endpoint
                else: os.environ.pop("HF_ENDPOINT",None)
                print("качаю:",e["repo"],("(зеркало)" if endpoint else ""),"своб %.1fГБ"%free(),flush=True)
                snapshot_download(repo_id=e["repo"],allow_patterns=inc,local_dir=e["path"])
                print("готово:",e["path"],flush=True); ok=True; break
            except Exception as ex: print("err",("зеркало" if endpoint else "hf"),e["repo"],str(ex)[:90],flush=True)
        os.environ.pop("HF_ENDPOINT",None)
print("КАРТА: %d disk-моделей, качаю недостающие в %d потоков"%(len(m),WORKERS),flush=True)
ts=[threading.Thread(target=worker) for _ in range(WORKERS)]
[t.start() for t in ts]; [t.join() for t in ts]
print("ОЧЕРЕДЬ ЗАВЕРШЕНА",flush=True)
