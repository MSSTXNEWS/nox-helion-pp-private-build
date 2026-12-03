# -*- coding: utf-8 -*-
"""hydrate_ram: по state/load_map.json (нет — по model_map.json) кладёт все target==ram модели в RAM (tmpfs):
уже в RAM -> проверка; есть на диске -> копия в RAM (параллельно); нет нигде -> в списке MISSING (их качает download_all). Ничего не удаляет."""
import os,sys,json,shutil,time,threading,queue
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import download_all as D
def main():
    try: lm=json.load(open(D.LM))["models"]
    except Exception:
        mp=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"model_map.json"))); lm=D.build_load_map(mp)
    ents={e["name"]:e for e in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"model_map.json")))}
    os.makedirs(D.RAMDIR,exist_ok=True); Q=queue.Queue(); st={"hot":0,"copied":0,"missing":[],"nofit":[]}; lk=threading.Lock()
    for m in sorted([m for m in lm if m["target"]=="ram"],key=lambda m:m["load_order"]):
        e=ents.get(m["name"]) or {"name":m["name"],"include":m.get("include"),"path":m["disk_path"]}
        if D.complete(m["ram_path"],e)[0]: st["hot"]+=1; continue
        src=m["disk_path"]
        if os.path.islink(src) or not D.complete(src,e)[0]: st["missing"].append(m["name"]); continue
        Q.put((m,e,src))
    def w():
        while True:
            try: m,e,src=Q.get_nowait()
            except queue.Empty: return
            gb=D.complete(src,e)[2]/1e9
            if not D.reserve("ram",gb): print("NOFIT RAM",m["name"],"%.1fГБ"%gb,flush=True); st["nofit"].append(m["name"]); continue
            try:
                for f in D.files_of(src,e.get("include")):
                    t=os.path.join(m["ram_path"],os.path.relpath(f,src)); os.makedirs(os.path.dirname(t),exist_ok=True)
                    shutil.copyfile(f,t+".part"); os.replace(t+".part",t)
                with lk: st["copied"]+=1
                print("RAM <- диск",m["name"],"%.1fГБ"%gb,flush=True)
            except Exception as ex: print("err",m["name"],str(ex)[:80],flush=True); st["missing"].append(m["name"])
            finally: D.release("ram",gb)
    ts=[threading.Thread(target=w) for _ in range(max(1,D.WORKERS))]; [t.start() for t in ts]; [t.join() for t in ts]
    print("HYDRATE: уже в RAM %d | скопировано с диска %d | нет на диске (нужен download_all) %d | не влезло в RAM %d"%(st["hot"],st["copied"],len(st["missing"]),len(st["nofit"])),flush=True)
    json.dump(st,open(D.R+"/state/hydrate_report.json","w"),ensure_ascii=False)
    return 10 if st["missing"] else 0
if __name__=="__main__": sys.exit(main())
