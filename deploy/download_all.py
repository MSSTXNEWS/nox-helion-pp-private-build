# -*- coding: utf-8 -*-
"""download_all: качает ВСЕ недостающие модели из model_map.json в NOX_DL_WORKERS потоков.
stream_ok -> RAM (tmpfs, NOX_RAMDIR/<name>, как stream_loader/models53), остальное -> диск (models/...).
Докачка (HF resume), проверка, манифест state/downloaded_manifest.tsv. НИЧЕГО не удаляет."""
import json,os,glob,shutil,threading,queue,re,time,fnmatch,sys
R=os.environ.get("NOX_ROOT","/workspace/nox"); os.chdir(R)
WORKERS=int(os.environ.get("NOX_DL_WORKERS","10")); FLOOR=float(os.environ.get("NOX_DL_FLOOR_GB","5"))
RAMDIR=os.environ.get("NOX_RAMDIR","/dev/shm/nox"); RAM_HEAD=float(os.environ.get("NOX_RAM_HEADROOM_GB","40"))
PER=int(os.environ.get("NOX_DL_FILE_WORKERS","4")); DRY=os.environ.get("NOX_DL_DRY")=="1"
os.environ.setdefault("HF_HOME",R+"/.cache/huggingface")  # кеш на ДИСКЕ, не в RAM
try:
    import hf_transfer; os.environ["HF_HUB_ENABLE_HF_TRANSFER"]="1"
except Exception: os.environ.pop("HF_HUB_ENABLE_HF_TRANSFER",None)
EXT=("*.gguf","*.safetensors","*.bin","*.onnx","*.pt","*.pth")
_SZ=re.compile(r"(\d+(?:\.\d+)?)\s*([BbMm])(?![a-z])")
def size_hint(e):
    for t in (e["name"],e.get("repo","").split("/")[-1]):
        m=_SZ.search(t)
        if m: return float(m.group(1))*(1 if m.group(2) in "Bb" else 0.001)
    return 1.0 if any(x in e["name"].lower() for x in ("tiny","nano")) else 20.0
def abspath(p): return p if p.startswith("/") else R+"/"+p
def ram_path(e): return RAMDIR.rstrip("/")+"/"+e["name"]
def files_of(d,inc):
    pats=inc.split("|") if inc else list(EXT); out=[]   # "a|b" = несколько шаблонов
    for pt in pats:
        out+=glob.glob(d+"/**/"+pt,recursive=True)
    return sorted(set(f for f in out if os.path.isfile(f) and "/.cache/" not in f))
def complete(d,e):
    """(ok,nfiles,bytes). ok: есть файлы, все >0, нет .incomplete, шарды -0000N-of-0000M полны."""
    if not os.path.isdir(d): return False,0,0
    fs=files_of(d,e.get("include"))
    if not fs: return False,0,0
    if glob.glob(d+"/.cache/huggingface/download/*.incomplete") or glob.glob(d+"/**/*.incomplete",recursive=True): return False,len(fs),0
    tot=0
    for f in fs:
        s=os.path.getsize(f)
        if s<=0: return False,len(fs),tot
        tot+=s
    groups={}
    for f in fs:
        m=re.search(r"-(\d+)-of-(\d+)",os.path.basename(f))
        if m: groups.setdefault((re.sub(r"-\d+-of-\d+","",f),m.group(2)),set()).add(m.group(1))
    for (_,n),have in groups.items():
        if len(have)<int(n): return False,len(fs),tot
    return True,len(fs),tot
def present(e):
    for d in (abspath(e["path"]),ram_path(e)):
        ok,n,b=complete(d,e)
        if ok: return d,n,b
    return None
def disk_free(): return shutil.disk_usage(R).free/1e9
def ram_free():
    try:
        av=0
        for l in open("/proc/meminfo"):
            if l.startswith("MemAvailable"): av=int(l.split()[1])/1e6
        os.makedirs(RAMDIR,exist_ok=True)
        t=shutil.disk_usage(RAMDIR).free/1e9
        return max(0.0,min(t,av-RAM_HEAD))
    except Exception: return 0.0
def est_gb(e):
    try:
        from huggingface_hub import HfApi
        info=HfApi().model_info(e["repo"],files_metadata=True); pat=e.get("include")
        return sum((s.size or 0) for s in info.siblings if (not pat) or fnmatch.fnmatch(s.rfilename,pat) or fnmatch.fnmatch(s.rfilename.split("/")[-1],pat))/1e9
    except Exception as ex:
        print("  (оценка размера не удалась %s: %s)"%(e["name"],str(ex)[:60]),flush=True); return None
_lock=threading.Lock(); _res={"disk":0.0,"ram":0.0}
def reserve(tier,gb):
    with _lock:
        fr=disk_free()-FLOOR if tier=="disk" else ram_free()
        if fr-_res[tier]-gb<0: return False
        _res[tier]+=gb; return True
def release(tier,gb):
    with _lock: _res[tier]=max(0.0,_res[tier]-gb)
MAN=R+"/state/downloaded_manifest.tsv"; _mlock=threading.Lock(); RES={"downloaded":[],"present":[],"skipped":[],"failed":[]}
def manifest(e,tier,d,n,b,st):
    with _mlock:
        new=not os.path.exists(MAN)
        with open(MAN,"a") as f:
            if new: f.write("ts\tname\tpath\ttier\tbytes\tfiles\tstatus\n")
            f.write("%s\t%s\t%s\t%s\t%d\t%d\t%s\n"%(time.strftime("%F %T"),e["name"],d,tier,b,n,st))
def fetch(e,dest):
    from huggingface_hub import snapshot_download
    inc=[e["include"]] if e.get("include") else None
    for attempt in range(3):
        for ep in ("","https://hf-mirror.com"):
            try:
                if ep: os.environ["HF_ENDPOINT"]=ep
                else: os.environ.pop("HF_ENDPOINT",None)
                snapshot_download(repo_id=e["repo"],allow_patterns=inc,local_dir=dest,max_workers=PER)
                os.environ.pop("HF_ENDPOINT",None); return True
            except Exception as ex: print("  err %s %s%s: %s"%(e["name"],"mirror " if ep else "",attempt,str(ex)[:100]),flush=True)
    os.environ.pop("HF_ENDPOINT",None); return False
def link_ram(e,d):
    """Чтобы реестр/топология видели RAM-модель по штатному пути; только если путь свободен/битая ссылка."""
    p=abspath(e["path"])
    try:
        if os.path.islink(p) and not os.path.exists(p): os.unlink(p)
        if not os.path.lexists(p): os.makedirs(os.path.dirname(p),exist_ok=True); os.symlink(d,p)
    except Exception: pass
def worker(Q):
    while True:
        try: e=Q.get_nowait()
        except queue.Empty: return
        n=e["name"]; sz=est_gb(e); g=sz if sz is not None else size_hint(e)*0.6
        tier=None
        if e.get("stream_ok") and reserve("ram",g): tier="ram"
        elif reserve("disk",g): tier="disk"
        if not tier:
            why="нет места: ~%.1fГБ, диск своб %.1fГБ (пол %.0f), RAM своб %.1fГБ"%(g,disk_free(),FLOOR,ram_free())
            print("SKIP %s: %s"%(n,why),flush=True); RES["skipped"].append((n,why)); continue
        dest=ram_path(e) if tier=="ram" else abspath(e["path"])
        if tier=="disk" and os.path.islink(dest) and not os.path.exists(dest): os.unlink(dest)
        print("КАЧАЮ [%s] %s %s ~%.1fГБ -> %s"%(tier,n,e["repo"],g,dest),flush=True)
        try:
            os.makedirs(dest,exist_ok=True); ok=fetch(e,dest)
            c,nf,b=complete(dest,e)
            if ok and c:
                print("ГОТОВО %s %.2fГБ %d файл."%(n,b/1e9,nf),flush=True); manifest(e,tier,dest,nf,b,"ok"); RES["downloaded"].append(n)
                if tier=="ram": link_ram(e,dest)
            else:
                print("FAIL %s (verify=%s)"%(n,c),flush=True); manifest(e,tier,dest,nf,b,"fail"); RES["failed"].append(n)
        finally: release(tier,g)
LM=R+"/state/load_map.json"
def build_load_map(mp,est=None):
    out=[]
    for e in sorted([x for x in mp if x.get("repo")],key=lambda e:(e.get("priority",9),size_hint(e),e["name"])):
        tgt="ram" if e.get("stream_ok") else "disk"; dp=abspath(e["path"]); rp=ram_path(e)
        c,nf,b=complete(rp if tgt=="ram" else dp,e)
        if not c and tgt=="ram": c,nf,b=complete(dp,e)
        out.append({"name":e["name"],"repo":e["repo"],"include":e.get("include"),"target":tgt,"path":rp if tgt=="ram" else dp,"disk_path":dp,"ram_path":rp,"priority":e.get("priority",9),"present":c,"bytes":b if c else (est or {}).get(e["name"]),"shards":nf if c else None})
    for i,x in enumerate(out): x["load_order"]=i
    os.makedirs(R+"/state",exist_ok=True); json.dump({"ts":time.strftime("%F %T"),"ramdir":RAMDIR,"models":out},open(LM,"w"),ensure_ascii=False,indent=1)
    return out
def main():
    mp=None
    for p in (os.path.join(os.path.dirname(os.path.abspath(__file__)),"model_map.json"),"deploy/model_map.json","state/model_map.json"):
        if os.path.exists(p): mp=json.load(open(p)); break
    if mp is None: print("нет model_map.json"); return 2
    os.makedirs(R+"/state",exist_ok=True); todo=[]
    for e in mp:
        if not e.get("repo"): continue
        pr=present(e)
        if pr: RES["present"].append(e["name"]); continue
        if os.path.exists(R+"/state/vacated/%s.manifest.json"%e["name"]): continue
        todo.append(e)
    todo.sort(key=lambda e:(e.get("priority",9),size_hint(e),e["name"]))
    print("КАРТА %d: уже есть %d, недостаёт %d; потоков %d; диск своб %.1fГБ; RAM-бюджет %.1fГБ (%s)"%(len(mp),len(RES["present"]),len(todo),WORKERS,disk_free(),ram_free(),RAMDIR),flush=True)
    if DRY:
        for e in todo: print("  TODO p%s %-22s %s %s"%(e.get("priority"),e["name"],"RAM" if e.get("stream_ok") else "disk",e["path"]))
        return 0
    Q=queue.Queue(); [Q.put(e) for e in todo]
    ts=[threading.Thread(target=worker,args=(Q,)) for _ in range(max(1,WORKERS))]
    [t.start() for t in ts]; [t.join() for t in ts]
    build_load_map(mp); print("load_map: "+LM,flush=True)
    json.dump({"ts":time.strftime("%F %T"),**{k:v for k,v in RES.items()}},open(R+"/state/download_report.json","w"),ensure_ascii=False,indent=1)
    print("=== ИТОГ: скачано %d | уже было %d | нет места %d | ошибки %d ==="%(len(RES["downloaded"]),len(RES["present"]),len(RES["skipped"]),len(RES["failed"])),flush=True)
    for n,w in RES["skipped"]: print("  skipped:",n,"-",w)
    for n in RES["failed"]: print("  failed:",n)
    return 0
if __name__=="__main__": sys.exit(main())
