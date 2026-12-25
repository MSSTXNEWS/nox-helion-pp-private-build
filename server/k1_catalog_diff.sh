cd /workspace/nox
python3 - <<'PY'
import json,os,fnmatch,subprocess
d=json.load(open('config/download_catalog.v5.json'))
ms=[m for m in d['items'] if m.get('kind')=='model']
print('keys',sorted(ms[0].keys()))
print('first',json.dumps({k:ms[0][k] for k in ms[0] if k not in('execution',)},ensure_ascii=False)[:900])
allf=subprocess.run("find /workspace/nox/models /dev/shm /workspace/nox/voice_models -type f -size +20M 2>/dev/null",shell=True,capture_output=True,text=True).stdout.split()
bn=[os.path.basename(p) for p in allf]
ok=[];no=[]
for m in ms:
    pat=m.get('file_pattern') or ''
    hit=[b for b in bn if pat and fnmatch.fnmatch(b.lower(),pat.lower())]
    rp=m.get('repo') or m.get('hf_repo') or m.get('source') or ''
    row=(m['id'],str(rp)[:48],pat[:40],str(m.get('catalog_tier')),str(m.get('download_mode'))[:14])
    (ok if hit else no).append(row)
print('present',len(ok),'missing',len(no),'files_scanned',len(allf))
for r in no: print(r)
PY
