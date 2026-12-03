import os,json,subprocess,time,glob as G
R="/workspace/nox"
def sh(c): return subprocess.run(["bash","-lc",c],capture_output=True,text=True).stdout.strip()
KEEP=["body","student","/core","35b-a3b","qwen3.6","opus","glm-4","coder","30b-a3b","qwq","qwen3-32b","flux","comfy","draw","bge","/nli","deberta","skywork","gliner","cedr","dusha","ruroberta","shieldgemma","guard","helsinki","opus-mt","mt-ru","mt-es","gen_fuser","pairrm","math","reranker","context","-1m","draft","0.5b","nemotron","tlite","qwen-vl","vl-reward","minicheck","lynx","zeroshot"]
TS=time.strftime("%Y%m%d_%H%M%S"); os.makedirs(R+"/state",exist_ok=True); LOG=open(f"{R}/state/junk_del_{TS}.log","a"); freed=0
for p in G.glob(R+"/**/*.incomplete",recursive=True)+G.glob(R+"/**/*.gguf.bak*",recursive=True)+G.glob(R+"/**/*.safetensors.bak*",recursive=True)+G.glob(R+"/**/*.bin.bak*",recursive=True):
    try: s=os.path.getsize(p); LOG.write(f"JUNK {s} {p}\n"); os.remove(p); freed+=s
    except Exception: pass
for d in ["/root/.cache/huggingface/hub",R+"/.cache/huggingface/hub","/root/.cache/pip"]:
    if os.path.isdir(d):
        try: freed+=int(sh(f"du -sb {d} 2>/dev/null|cut -f1") or 0); sh(f"rm -rf {d}")
        except Exception: pass
reg={"keep_disk":[],"review":[]}
for dp,dn,fn in os.walk(R+"/models"):
    if any(f.endswith((".gguf",".safetensors",".bin")) for f in fn):
        s=0
        for f in fn:
            fp=os.path.join(dp,f)
            try: s+=os.path.getsize(fp)
            except Exception: pass
        low=dp.lower(); cls="keep_disk" if any(k in low for k in KEEP) else "review"
        reg[cls].append({"path":dp.replace(R+"/",""),"gb":round(s/1e9,2)})
reg["keep_disk"].sort(key=lambda x:-x["gb"]); reg["review"].sort(key=lambda x:-x["gb"])
json.dump(reg,open(R+"/state/disk_registry.json","w"),ensure_ascii=False,indent=1); LOG.close()
print("ОСВОБОЖДЕНО мусора: %.1fГБ"%(freed/1e9))
print("=== НУЖНО НА ДИСКЕ (keep), топ-15 ===")
for x in reg["keep_disk"][:15]: print("  %6.2f ГБ  %s"%(x["gb"],x["path"]))
print("=== НА РЕВИЗИЮ (review: кандидаты в поток/снос), топ-20 ===")
for x in reg["review"][:20]: print("  %6.2f ГБ  %s"%(x["gb"],x["path"]))
print("реестр: state/disk_registry.json")
print("свободно:",sh("df -h /workspace|tail -1"))
