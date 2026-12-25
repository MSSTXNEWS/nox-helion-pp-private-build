cd /workspace/nox
python3 - <<'PY'
import json,os,glob
d=json.load(open('config/download_catalog.v5.json'))
print('keys',list(d.keys())[:12],d.get('counts'))
ms=d.get('models') or d.get('items') or []
print('n',len(ms)); 
if ms: print('sample',json.dumps(ms[0],ensure_ascii=False)[:500])
have={os.path.basename(p).lower() for p in glob.glob('/workspace/nox/**/*.gguf',recursive=True)}
miss=[];ok=0
for m in ms:
    if not isinstance(m,dict): continue
    s=json.dumps(m).lower()
    nm=m.get('name') or m.get('id') or m.get('repo') or ''
    f=m.get('file') or m.get('filename') or m.get('path') or ''
    hit=os.path.basename(str(f)).lower() in have if f else False
    ok+=hit
    if not hit: miss.append((str(m.get('id') or nm)[:40],str(m.get('role') or m.get('group') or '')[:14],str(f)[:70],m.get('size_gb') or m.get('gb') or ''))
print('present',ok,'missing',len(miss))
for x in miss[:95]: print(x)
PY
