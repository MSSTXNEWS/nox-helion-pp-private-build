#!/bin/bash
F=/workspace/nox/organs/swarm/proposal_promoter.py; B=$(ls -t /workspace/nox/swap/conf_backup/proposal_promoter.py.bak_* | tail -1)
echo orig=$B; cp $B $F
python3 - <<'PY'
F='/workspace/nox/organs/swarm/proposal_promoter.py'
L=open(F,encoding='utf-8').read().split('\n'); o=[]; i=0; n=0
while i<len(L):
    o.append(L[i])
    if "for pf in sorted(d100.rglob('*.py')):" in L[i] and n==0:
        ind=len(L[i+1])-len(L[i+1].lstrip()); o.append(' '*ind+"if not pf.is_file(): continue  # k1x"); n=1
    i+=1
open(F,'w',encoding='utf-8').write('\n'.join(o)); print('patched',n)
PY
python3 -m py_compile $F && echo compile_ok || { cp $B $F; echo ROLLED_BACK; }
sed -n 64,70p $F
supervisorctl restart nox_proposal_promoter; sleep 20; supervisorctl status nox_proposal_promoter | cut -c1-80
sha256sum $F | cut -c1-16
