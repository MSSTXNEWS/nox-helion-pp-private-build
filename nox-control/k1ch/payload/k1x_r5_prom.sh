#!/bin/bash
N=/workspace/nox; F=$N/organs/swarm/proposal_promoter.py; B=$N/swap/conf_backup; T=$(date +%s)
cp $F $B/proposal_promoter.py.bak_$T
python3 - <<'PY'
import re
p='/workspace/nox/organs/swarm/proposal_promoter.py'; s=open(p).read()
if 'is_file()' in s.split("for pf in sorted(d100.rglob('*.py')):")[1][:200]: print('already patched')
else:
    s=s.replace("for pf in sorted(d100.rglob('*.py')):\n","for pf in sorted(d100.rglob('*.py')):\n        if not pf.is_file(): continue  # k1x: каталоги с суффиксом .py (ch_36/...K1_12.py)\n",1)
    open(p,'w').write(s); print('patched')
PY
python3 -m py_compile $F && echo compile_ok; sed -n 64,70p $F | cut -c1-120
sha256sum $F | cut -c1-16
supervisorctl restart nox_proposal_promoter 2>&1 | tail -2; sleep 25; supervisorctl status nox_proposal_promoter; tail -c 300 $N/logs/pods/nox_proposal_promoter.log | cut -c1-200
echo "rollback: cp $B/proposal_promoter.py.bak_$T $F; supervisorctl restart nox_proposal_promoter"
