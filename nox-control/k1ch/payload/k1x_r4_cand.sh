#!/bin/bash
N=/workspace/nox; Y=$N/config/llama-swap-v27-incoming.candidate.yaml; B=$N/swap/conf_backup
cp $Y $B/llama-swap-v27-incoming.candidate.yaml.bak_$(date +%s)
python3 - <<'PY'
import re,yaml
p='/workspace/nox/config/llama-swap-v27-incoming.candidate.yaml'; t=open(p).read().split('\n'); 
before=yaml.safe_load('\n'.join(t)); print('profiles before',list((before.get('models') or {}).keys()))
out=[];i=0;in_models=False;removed=[]
blocks=[];cur=None
for ln in t:
    if re.match(r'^models:\s*$',ln): in_models=True; out.append(ln); continue
    if in_models and re.match(r'^  [A-Za-z0-9_.-]+:\s*$',ln): cur=[ln]; blocks.append(cur); continue
    if in_models and cur is not None and (ln.startswith('    ') or ln.strip()=='' ): cur.append(ln); continue
    if in_models and cur is not None and re.match(r'^\S',ln): in_models=False; cur=None
    out.append(ln)
keep=[]
for b in blocks:
    txt='\n'.join(b)
    if re.search(r'Qwen3\.8-27B|gemma-3-27b',txt): removed.append(b[0].strip())
    else: keep.append(b)
# собрать обратно: находим позицию models:
res=[];done=False
for ln in out:
    res.append(ln)
    if re.match(r'^models:\s*$',ln) and not done:
        for b in keep: res+=b
        done=True
new='\n'.join(res); after=yaml.safe_load(new); print('removed',removed,'after',list((after.get('models') or {}).keys()))
if removed: open(p,'w').write(new); print('written')
PY
sha256sum $Y | cut -c1-16; for u in 8200 8290; do curl -s -m 8 -o /dev/null -w "$u %{http_code}\n" http://127.0.0.1:$u/v1/models; done
