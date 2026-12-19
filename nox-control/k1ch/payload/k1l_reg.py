#!/usr/bin/env python3
import json,time,shutil,sys
N='/workspace/nox'; R=N+'/features/REGISTRY.json'; S=N+'/state/k1l/smoke.tsv'
shutil.copy(R,f'{N}/swap/conf_backup/REGISTRY.json.bak_k1l_{int(time.time())}')
d=json.load(open(R)); names={e['name'] for e in d['entries']}; before=len(d['entries'])
sm={}
for l in open(S):
    p=l.rstrip('\n').split('\t')
    if len(p)>=3: sm[p[0]]=(p[1],p[2])
rr=open(N+'/state/k1l/rr_smoke.txt').read() if __import__('os').path.exists(N+'/state/k1l/rr_smoke.txt') else ''
def add(name,path,status,note):
    if name in names: return
    d['entries'].append({'name':name,'status':status,'path':path,'note':note,'by':'k1l','ts':int(time.time())})
P={'sam2.1':('models/vision/sam2.1-hiera-tiny','Apache-2.0'),'paddleocr-vl':('models/vision/paddleocr-vl-1.6','Apache-2.0'),'birefnet':('models/vision/birefnet','MIT'),
 'ace-step':('models/audio/ace-step-1.5','MIT'),'qwen3-asr':('models/voice/qwen3-asr-1.7b','Apache-2.0'),'real-esrgan':('models/vision/real-esrgan','лицензия сверить'),
 'demucs':('models/audio/demucs','MIT'),'minicheck':('models/spec/minicheck','MIT'),'restic':('bin_l/restic','BSD-2'),'gitleaks':('bin_l/gitleaks','MIT')}
for k,(p,lic) in P.items():
    r=sm.get(k)
    if r and r[0]=='PASS': add('l:'+k,'/workspace/nox/'+p,'downloaded_not_connected',f'{lic}; load-check PASS ({r[1]}); не подключено к API')
    elif r: add('l:'+k,'/workspace/nox/'+p,'downloaded_smoke_fail',f'{lic}; {r[1]}')
r=sm.get('coderankembed')
add('l:qwen3-embedding-4b','/workspace/nox/models/memory/qwen3-embed-4b','installed','llama-swap :8290 профиль qwen3embed4b, smoke dims=2560; bge-m3 :8082 не заменён')
if r and r[0]=='PASS': add('l:coderankembed','/workspace/nox/models/memory/coderankembed-gguf','installed','llama-swap :8290 профиль coderankembed; '+r[1])
add('l:river-dream','/workspace/nox/organs/mind/river_dream.py','installed','cron.d/nox_river_dream 23:30/01:30 UTC; REM выключен; facts+dreams артефакты')
add('l:venv-pkg-l1','/workspace/nox/venv_pkg','installed','lightrag-hku 1.5.7, smolagents 1.26.1, trafilatura 2.4.0, letta 0.34.12, mem0ai 2.2.1, graphiti-core 0.32.1, otel-exporter-otlp 1.46.2, demucs 4.1.0')
add('l:qwen3-reranker-4b','/workspace/nox/models/memory/qwen3-reranker-4b','installed' if 'ORDER_OK' in rr else 'downloaded_not_connected','yes/no-адаптер k1l_rr.py: '+('ORDER_OK, профиль qwen3rerank4b_yn' if 'ORDER_OK' in rr else 'порядок не подтверждён'))
d['updated_l1_ts']=int(time.time()); json.dump(d,open(R,'w'),ensure_ascii=False,indent=1)
print('entries',before,'->',len(d['entries']))
