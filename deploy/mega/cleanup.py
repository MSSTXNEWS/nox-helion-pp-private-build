# -*- coding: utf-8 -*-
"""Полная расчистка места перед мега-очередью: кэши, incomplete, HF-кэш, старые бэкапы,
нереференсные модели (sha в манифест, предохранитель >60%). Бэкапы отката обучения не трогает."""
import os,glob,subprocess,time,shutil
W="/workspace"; R=W+"/nox"
def sh(c): return subprocess.run(["bash","-lc",c],capture_output=True,text=True).stdout
def duG(p):
    try: return int((sh("du -sx '%s' 2>/dev/null|cut -f1"%p).strip() or "0"))/1e6
    except: return 0.0
def freeG():
    s=os.statvfs(W); return s.f_bavail*s.f_frsize/1e9
def rm(p):
    try:
        if p.endswith((".gguf",".safetensors",".bin")): return False
        if os.path.islink(p) or os.path.isfile(p): os.remove(p); return True
        if os.path.isdir(p): shutil.rmtree(p); return True
    except: pass
    return False
print("ДИСК до расчистки: своб %.1fГБ"%freeG())
freed=0.0; n=0
for pat in [W+"/**/*.incomplete",W+"/**/*.part",W+"/**/*.lock",R+"/**/__pycache__",R+"/**/*.pyc",R+"/agent/out/*.log"]:
    for p in glob.glob(pat,recursive=True):
        b=duG(p)
        if rm(p): freed+=b; n+=1
sh("apt-get clean 2>/dev/null; rm -rf /var/lib/apt/lists/* ~/.cache/pip 2>/dev/null")
links=sh("find %s/models -type l 2>/dev/null|head -1"%R).strip()
cache=os.path.expanduser("~/.cache/huggingface/hub")
if os.path.isdir(cache) and not links:
    b=duG(cache)
    if rm(cache): freed+=b; n+=1; print("HF-кэш снесён ~%.1fГБ"%b)
for d in (R+"/advisors",R+"/serve",R+"/state"):
    def _mt(x):
        try: return os.path.getmtime(x)
        except OSError: return 0
    for p in sorted([g for g in glob.glob(d+"/*.bak_*") if os.path.exists(g)],key=_mt,reverse=True)[3:]:
        if "bak_notrain" in p: continue
        b=duG(p)
        if rm(p): freed+=b; n+=1
# нереференсные модели
g1=sh("grep -rhoE '[A-Za-z0-9._-]+[.]gguf' %s --include='*.py' --include='*.sh' --include='*.yaml' --include='*.yml' --include='*.json' --include='*.txt' 2>/dev/null"%R)
g2=sh("grep -rhoE 'models/[A-Za-z0-9._/-]+' %s --include='*.py' --include='*.sh' --include='*.yaml' --include='*.yml' --include='*.json' --include='*.txt' 2>/dev/null"%R)
ref=set()
for line in (g1+"\n"+g2).split("\n"):
    line=line.strip().lower()
    if not line: continue
    ref.add(os.path.basename(line))
    for seg in line.split("/"):
        if seg: ref.add(seg)
PROT=("0.5b","0.6b","1.5b","1.7b","nano","draft","skywork","reward","judge","flux","comfy","sdxl","vae","clip","diffus","risov","draw","qwen3-30b","qwq","qwen3-32b")
now=time.time()
allg=[g for g in sh("find %s/models -type f -name '*.gguf' 2>/dev/null"%R).split("\n") if g.strip()]
tot=sum(os.path.getsize(g) for g in allg if os.path.exists(g))/1e9
def keep(p):
    low=p.lower()
    if os.path.basename(low) in ref: return True
    for seg in low.split("/"):
        if seg and seg in ref: return True
    for k in PROT:
        if k in low: return True
    try:
        if now-os.path.getmtime(p)<86400: return True
    except: pass
    return False
cand=[g for g in allg if not keep(g)]
cfree=sum(os.path.getsize(g) for g in cand if os.path.exists(g))/1e9
if cand and cfree<=0.6*tot:
    man=open(R+"/state/deleted_manifest.txt","a")
    for g in cand:
        try:
            sz=os.path.getsize(g)/1e9
            h=sh("sha256sum '%s' 2>/dev/null|cut -d' ' -f1"%g).strip()
            man.write("%s  %s  (mega-clean %.1fГБ)\n"%(h,g,sz)); os.remove(g); freed+=sz
            print("снёс нереференсную: %s %.1fГБ"%(g.replace(R+"/",""),sz))
        except: pass
    man.close()
elif cand:
    print("нереференсных %.1fГБ (>60%% моделей) — предохранитель, не трогаю"%cfree)
sh("find %s/models -type d -empty -delete 2>/dev/null"%R)
print("РАСЧИСТКА: освобождено ~%.1fГБ, объектов %d. ДИСК после: своб %.1fГБ"%(freed,n+len(cand),freeG()))
