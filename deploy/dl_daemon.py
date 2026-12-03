# -*- coding: utf-8 -*-
"""dl_daemon: докачка недостающих disk-моделей в WORKERS потоков. Порядок: нано/мелкие ПЕРВЫМИ (как studii/models53.priority).
Самодостаточен (копируется в OPS). Перед стартом диска: резерв MARGIN ГБ; размер оценивается через HF API и резервируется атомарно,
чтобы 10 потоков вместе не съели диск. Не влезает -> пропуск с причиной (HOLD), мелкие уже скачаны."""
import json,os,glob,shutil,threading,queue,re
R=os.environ.get("NOX_ROOT","/workspace/nox"); os.chdir(R); MARGIN=float(os.environ.get("NOX_DL_MARGIN","8")); WORKERS=int(os.environ.get("NOX_DL_WORKERS","10"))
try:
    import hf_transfer; os.environ["HF_HUB_ENABLE_HF_TRANSFER"]="1"
except Exception: os.environ.pop("HF_HUB_ENABLE_HF_TRANSFER",None)
_SZ=re.compile(r"(\d+(?:\.\d+)?)\s*([BbMm])(?![a-z])")
def size_hint(e):  # синхронно с studii/models53.size_hint (тест сверяет порядок)
    for t in (e["name"],e.get("repo","").split("/")[-1]):
        m=_SZ.search(t)
        if m: return float(m.group(1))*(1 if m.group(2) in "Bb" else 0.001)
    if any(x in e["name"].lower() for x in ("tiny","nano")): return 1.0
    if e.get("class")!="disk" or e["name"].startswith(("mt-","kokoro","silero")): return 0.5
    return 999.0
def present(e):
    d=e["path"] if e["path"].startswith("/") else R+"/"+e["path"]
    return any(glob.glob(d+"/**/"+x,recursive=True) for x in ("*.gguf","*.safetensors","*.bin","*.onnx"))
def load_map():
    for p in (os.path.join(os.path.dirname(os.path.abspath(__file__)),"model_map.json"),"deploy/model_map.json","state/model_map.json"):
        if os.path.exists(p): return json.load(open(p))
    return []
def plan(m):
    es=[e for e in m if e.get("class")=="disk" and e.get("repo") and not present(e) and not os.path.exists(R+"/state/vacated/%s.manifest.json"%e["name"])]  # вытесненные fallback не докачиваем (vacate.py restore)
    return sorted(es,key=lambda e:(size_hint(e),not e.get("stream_ok"),e["name"]))
def free(): return shutil.disk_usage("/workspace").free/1e9
_lock=threading.Lock(); _reserved=0.0
def est_gb(e):
    try:
        from huggingface_hub import HfApi
        import fnmatch
        info=HfApi().model_info(e["repo"],files_metadata=True); pat=e.get("include")
        return sum((s.size or 0) for s in info.siblings if not pat or fnmatch.fnmatch(s.rfilename,pat) or fnmatch.fnmatch(s.rfilename.split("/")[-1],pat))/1e9
    except Exception: return 0.0
def reserve(gb):
    global _reserved
    with _lock:
        if free()-_reserved-gb<MARGIN: return False
        _reserved+=gb; return True
def release(gb):
    global _reserved
    with _lock: _reserved=max(0.0,_reserved-gb)
def worker(Q,skipped):
    from huggingface_hub import snapshot_download
    while True:
        try: e=Q.get_nowait()
        except queue.Empty: return
        sz=est_gb(e)
        if not reserve(sz):
            print("HOLD(диск): %s ~%.1fГБ, своб %.1fГБ, MARGIN %.0fГБ"%(e["name"],sz,free(),MARGIN),flush=True); skipped.append(e["name"]); continue
        inc=[e["include"]] if e.get("include") else None
        for endpoint in ["","https://hf-mirror.com"]:
            try:
                if endpoint: os.environ["HF_ENDPOINT"]=endpoint
                else: os.environ.pop("HF_ENDPOINT",None)
                print("качаю:",e["name"],e["repo"],"~%.1fГБ"%sz,("(зеркало)" if endpoint else ""),"своб %.1fГБ"%free(),flush=True)
                snapshot_download(repo_id=e["repo"],allow_patterns=inc,local_dir=e["path"])
                print("готово:",e["path"],flush=True); break
            except Exception as ex: print("err",("зеркало" if endpoint else "hf"),e["repo"],str(ex)[:90],flush=True)
        os.environ.pop("HF_ENDPOINT",None); release(sz)
if __name__=="__main__":
    m=load_map(); P=plan(m); Q=queue.Queue(); [Q.put(e) for e in P]; skipped=[]
    print("КАРТА: %d моделей, недостаёт %d, качаю в %d потоков, мелкие первыми: %s"%(len(m),len(P),WORKERS,", ".join(e["name"] for e in P[:6])),flush=True)
    ts=[threading.Thread(target=worker,args=(Q,skipped)) for _ in range(WORKERS)]
    [t.start() for t in ts]; [t.join() for t in ts]
    print("ОЧЕРЕДЬ ЗАВЕРШЕНА; пропущено по месту: %s"%(skipped or "нет"),flush=True)
