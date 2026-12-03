# -*- coding: utf-8 -*-
"""NOX мега-очередь загрузки: качает всё нужное параллельно (до 6), не останавливается
пока не скачает всё. Диск-страж: большие ждут места. hf докачивает с обрыва. Персистентна."""
import os,time,subprocess
ROOT="/workspace/nox"; ST=ROOT+"/state"; DONE=ST+"/dl_done.txt"; LOG=ROOT+"/agent/out"
MARGIN=5; WORKERS=6
os.makedirs(LOG,exist_ok=True); os.makedirs(ST,exist_ok=True)
DL="hf download" if subprocess.run(["bash","-lc","command -v hf"],capture_output=True).returncode==0 else "huggingface-cli download"
QUEUE=[
 ("bartowski/Qwen2.5-0.5B-Instruct-GGUF","models/draft/qwen05b","*Q4_K_M*.gguf",1),
 ("urchade/gliner_multi-v2.1","models/spec/gliner","",1),
 ("MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7","models/spec/nli","",1),
 ("Helsinki-NLP/opus-mt-ru-es","models/spec/mt-ru-es","",1),
 ("Helsinki-NLP/opus-mt-es-ru","models/spec/mt-es-ru","",1),
 ("lytang/MiniCheck-Flan-T5-Large","models/spec/minicheck","",2),
 ("BAAI/bge-m3","models/memory/bge-m3","",3),
 ("BAAI/bge-reranker-v2-m3","models/memory/bge-reranker","",2),
 ("ggml-org/Qwen2.5-VL-7B-Instruct-GGUF","models/vision/qwen-vl","*Q4_K_M*.gguf",7),
 ("MoritzLaurer/deberta-v3-base-zeroshot-v2.0","models/spec/zeroshot","",1),
 ("unsloth/Qwen3-30B-A3B-Instruct-2507-GGUF","models/subcores/qwen3-30b-a3b-instruct","*Q4_K_M*.gguf",18),
 ("bartowski/Qwen_QwQ-32B-GGUF","models/warm/qwq-32b","*Q4_K_M*.gguf",20),
 ("bartowski/Qwen2.5-14B-Instruct-1M-GGUF","models/context/qwen25-14b-1m","*Q4_K_M*.gguf",9),
 ("bartowski/Qwen2.5-7B-Instruct-1M-GGUF","models/context/qwen25-7b-1m","*Q4_K_M*.gguf",5),
 ("bartowski/Qwen_Qwen3-32B-GGUF","models/warm/qwen3-32b","*Q4_K_M*.gguf",19),
]
def free_gb():
    s=os.statvfs("/workspace"); return s.f_bavail*s.f_frsize/1e9
def done_set():
    return set(x for x in open(DONE).read().split("\n") if x) if os.path.exists(DONE) else set()
def mark(r): open(DONE,"a").write(r+"\n")
def already(dst):
    p=os.path.join(ROOT,dst)
    if not os.path.isdir(p): return False
    for f in os.listdir(p):
        if f.endswith((".gguf",".safetensors",".bin")) or f=="config.json": return True
    return False
procs={}
print("МЕГА-ОЧЕРЕДЬ: %d моделей, до %d потоков, запас диска %dГБ"%(len(QUEUE),WORKERS,MARGIN))
while True:
    dn=done_set()
    pending=[q for q in QUEUE if q[0] not in dn and not already(q[1])]
    if not pending and not procs:
        print("=== ВСЁ СКАЧАНО ==="); break
    for repo in list(procs):
        if procs[repo].poll() is not None:
            rc=procs[repo].returncode
            if rc==0: mark(repo); print("готово:",repo)
            else: print("повтор позже (rc=%s):"%rc,repo)
            del procs[repo]
    for repo,dst,inc,need in pending:
        if repo in procs or len(procs)>=WORKERS: 
            if len(procs)>=WORKERS: break
            continue
        if free_gb()-need < MARGIN: continue
        os.makedirs(os.path.join(ROOT,dst),exist_ok=True)
        cmd="cd %s && %s '%s' %s --local-dir '%s'"%(ROOT,DL,repo,("--include '%s'"%inc if inc else ""),dst)
        lf=open(os.path.join(LOG,"mq_%s.log"%os.path.basename(dst)),"a")
        procs[repo]=subprocess.Popen(["bash","-lc",cmd],stdout=lf,stderr=lf)
        print("качаю:",repo,"(своб %.1fГБ, потоков %d)"%(free_gb(),len(procs)))
    time.sleep(12)
