# NOX саморазумный менеджер — одна итерация (служба под supervisor зовёт в цикле)
import os,glob,shutil,json,time,subprocess,urllib.request
R="/workspace/nox"; OPS=R+"/ops/nox_manager"; os.chdir(R)
def sh(c): return subprocess.run(["bash","-lc",c],capture_output=True,text=True).stdout.strip()
def free(): return shutil.disk_usage("/workspace").free/1e9
log=[]
# 1 чистка разумно: только при нехватке (<10ГБ) — мусор + HF-кеш, веса не трогаем
if free()<10:
    for p in glob.glob(R+"/**/*.incomplete",recursive=True)+glob.glob(R+"/**/*.gguf.bak*",recursive=True):
        try: os.remove(p)
        except Exception: pass
    for d in ["/root/.cache/huggingface/hub",R+"/.cache/huggingface/hub","/root/.cache/pip"]:
        if os.path.isdir(d): sh("rm -rf "+d)
    log.append("чистка@%.1fГБ"%free())
# 2 докачка карты в 10 потоков: если есть недостающее disk-модели и место
try:
    mp=json.load(open(OPS+"/model_map.json"))
    miss=[e for e in mp if e.get("class")=="disk" and e.get("repo") and not(glob.glob(e["path"]+"/*.gguf") or glob.glob(e["path"]+"/*.safetensors") or glob.glob(e["path"]+"/*.bin"))]
    DA=R+"/control_repo/deploy/download_all.sh"
    if miss and os.path.exists(DA) and not sh("pgrep -f download_all"):  # предпочитаем download_all (RAM+диск, манифест)
        sh("nohup setsid timeout 6h bash %s >> %s/logs/download_all.log 2>&1 < /dev/null &"%(DA,R)); log.append("download_all:%d недост."%len(miss))
    elif miss and free()>6 and not sh("pgrep -f nox_manager/dl_daemon.py"):
        sh("cp %s/model_map.json %s/state/model_map.json; HF_HUB_ENABLE_HF_TRANSFER=1 nohup %s/venv/bin/python %s/dl_daemon.py >%s/agent/out/dl_daemon.log 2>&1 &"%(OPS,R,R,OPS,R))
        log.append("докачка:%d недост."%len(miss))
    elif not miss: log.append("карта полна")
except Exception as e: log.append("карта_err:"+str(e)[:50])
# 3 само-лечение каскада: swap должен отдавать >=8 моделей
try:
    n=len(json.load(urllib.request.urlopen("http://127.0.0.1:8200/v1/models",timeout=8)).get("data",[]))
    if n<8: sh("supervisorctl restart nox_llama_swap"); log.append("каскад<8(%d)->рестарт"%n)
    else: log.append("каскад:%d"%n)
except Exception: log.append("swap_нд")
# 4 осознание: код и задачи нокс
try:
    work={"ts":int(time.time()),"kod":[],"done":[],"open":[]}
    for pat in ["agent/self_build/**/*.py","ops/claude/**/*.py","ops/dispatch_brain/*.py","runners/*.py"]:
        for fp in glob.glob(R+"/"+pat,recursive=True)[:300]: work["kod"].append(fp.replace(R+"/",""))
    for pat in ["state/*plan*.json*","state/*task*.json*"]:
        for fp in glob.glob(R+"/"+pat,recursive=True)[:300]:
            (work["done"] if "done" in fp.lower() else work["open"]).append(fp.replace(R+"/",""))
    for k in work:
        if isinstance(work[k],list): work[k]=sorted(set(work[k]))
    json.dump(work,open(R+"/state/nox_work.json","w"),ensure_ascii=False)
    log.append("осозн:код%d/done%d/open%d"%(len(work["kod"]),len(work["done"]),len(work["open"])))
except Exception as e: log.append("осозн_err:"+str(e)[:50])
open(R+"/state/manager_loop.log","a").write(time.strftime("%F %T ")+" | ".join(log)+"\n")
print(time.strftime("%T"),"|".join(log),flush=True)
