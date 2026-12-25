import json,os,shutil,time,concurrent.futures as cf
from huggingface_hub import snapshot_download
OUT='/workspace/nox/staging/catalog_dl'; os.makedirs(OUT,exist_ok=True)
LOG=OUT+'/_status.jsonl'
SKIP={'MODEL-025','MODEL-026','MODEL-015','MODEL-038','MODEL-088','MODEL-091','MODEL-033'}  # крупные >12 ГБ или gated; позже отдельно
d=json.load(open('/workspace/nox/config/download_catalog.v5.json'))
ms=[m for m in d['items'] if m.get('kind')=='model' and not m.get('file_pattern') and m.get('repo') and m['id'] not in SKIP]
def have(m):
    p=m.get('local_path') or ''
    return bool(p) and os.path.isdir(p) and any(os.scandir(p))
ms=[m for m in ms if not have(m)]
ms.sort(key=lambda m:{'HOT':0,'WARM':1,'COLD':2}.get(m.get('catalog_tier'),3))
def free_gb(): return shutil.disk_usage('/workspace').free/2**30
def go(m):
    if free_gb()<20: r='SKIP_DISK'
    else:
        try:
            snapshot_download(m['repo'],local_dir=f"{OUT}/{m['id']}__{m['repo'].replace('/','__')}",max_workers=16,
                              allow_patterns=None,ignore_patterns=['*.msgpack','*.h5','*.onnx_data','original/*','*.ot'])
            r='OK'
        except Exception as e: r='FAIL '+str(e)[:120]
    open(LOG,'a').write(json.dumps({'ts':int(time.time()),'id':m['id'],'repo':m['repo'],'r':r,'free_gb':round(free_gb(),1)})+'\n'); return r
open(LOG,'a').write(json.dumps({'ts':int(time.time()),'start':len(ms),'free_gb':round(free_gb(),1)})+'\n')
with cf.ThreadPoolExecutor(6) as ex: list(ex.map(go,ms))
open(LOG,'a').write(json.dumps({'ts':int(time.time()),'done':True})+'\n')
