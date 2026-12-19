#!/usr/bin/env python3
# read-only: webserve vs git commit; sw.js precache 200; vendor sums; headers; :8091 endpoints
import subprocess,sys,os,re,json,hashlib,urllib.request,concurrent.futures as cf
N='/workspace/nox'; W=N+'/webserve'; R=N+'/state/lanes_repo'; C=sys.argv[1]; T=str(os.getpid())
S=N+'/state/audit_live/web_cmp_'+T; os.makedirs(S,exist_ok=True)
def sh(c,t=120):
    p=subprocess.run(['bash','-c',c],capture_output=True,text=True,timeout=t); return p.returncode,(p.stdout+p.stderr).strip()
rc,o=sh(f'git -C {R} archive {C} | tar -x -C {S}'); print('archive rc',rc,o[:100])
def tree(root):
    d={}
    for dp,dn,fn in os.walk(root):
        rel=os.path.relpath(dp,root)
        if rel=='.': rel=''
        if rel.startswith('vendor') : dn[:]=[]; continue
        for f in fn:
            p=os.path.join(dp,f); r=os.path.join(rel,f)
            if r=='config.runtime.js': continue
            h=hashlib.sha256(open(p,'rb').read()).hexdigest()[:16]; d[r]=h
    return d
g=tree(S); w=tree(W)
miss=[k for k in g if k not in w]; extra=[k for k in w if k not in g]; diff=[k for k in g if k in w and g[k]!=w[k]]
print('git_files',len(g),'web_files',len(w),'недостающих',len(miss),'лишних',len(extra),'другой_sha',len(diff))
print('miss',miss[:8]); print('extra',extra[:8]); print('diff',diff[:8])
# sw.js
sw=open(W+'/sw.js',encoding='utf-8').read()
paths=sorted(set(re.findall(r'["\'](/?[A-Za-z0-9_./@%-]+\.(?:js|css|html|json|webmanifest|png|svg|ico|woff2|wasm|mjs|onnx|webp|jpg))["\']',sw)))
print('sw_paths',len(paths))
def get(p):
    u='http://127.0.0.1:8081/'+p.lstrip('/')
    try:
        with urllib.request.urlopen(u,timeout=8) as r: return p,r.status
    except urllib.error.HTTPError as e: return p,e.code
    except Exception as e: return p,0
with cf.ThreadPoolExecutor(8) as ex: rs=list(ex.map(get,paths))
bad=[(p,c) for p,c in rs if c!=200]; print('sw_200',len(rs)-len(bad),'не200',len(bad),bad[:10])
# vendor sums
tot=0;fail=0;bad_v=[]
for dp,dn,fn in os.walk(W+'/vendor'):
    for f in fn:
        if f in('SHA256SUMS','SHA256SUMS.txt'):
            rc,o=sh(f'cd {dp} && sha256sum -c {f} 2>&1 | grep -v ": OK" | grep -c .'); tot+=1
            n=int(o.split()[-1]) if o.split() and o.split()[-1].isdigit() else -1
            if n!=0: fail+=1; bad_v.append((os.path.relpath(dp,W),n))
print('vendor_sums_files',tot,'с_ошибками',fail,bad_v[:8])
# headers
for p in ['/','/index.html','/sw.js','/manifest.webmanifest','/manifest.json','/favicon.ico']:
    rc,o=sh(f"curl -sI -m5 http://127.0.0.1:8081{p} | grep -i -E '^HTTP|content-type|cache-control|content-length' | tr -d '\\r' | tr '\\n' ' '"); print('HDR',p,o[:170])
icons=[x for x in g if 'icon' in x.lower() and x.endswith('.png')][:3]
for p in icons:
    rc,o=sh(f"curl -sI -m5 http://127.0.0.1:8081/{p} | grep -i -E '^HTTP|content-type' | tr -d '\\r' | tr '\\n' ' '"); print('ICON',p,o[:100])
# :8091 endpoints without login
for p in ['/v7/health/routes','/v7/voice/status','/v7/graphics/status','/v7/health','/v7/subtitles','/v7/media/file/x','/v7/music/stems','/v7/video/render']:
    rc,o=sh(f"curl -s -m5 -o /dev/null -w '%{{http_code}}' http://127.0.0.1:8091{p}"); print('EP',p,o)
sh(f'rm -rf {S}')
