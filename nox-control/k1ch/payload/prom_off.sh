#!/bin/bash
cd /workspace/nox; [ -e channel/STOP ] && { echo STOP; exit 0; }
C=/etc/supervisor/conf.d/nox_proposal_promoter.conf; B=/workspace/nox/swap/conf_backup/nox_proposal_promoter.conf
mkdir -p /workspace/nox/swap/conf_backup; grep -q "sleep infinity" $C && { echo "already off"; } || {
cp $C $B; grep ^command= $C | cut -c1-200
python3 - <<'PY'
import re
p='/etc/supervisor/conf.d/nox_proposal_promoter.conf'; t=open(p).read()
t=re.sub(r'^command=.*$','command=/bin/sleep infinity ; PROMOTER_DISABLED_BY_OWNER_19_12_original_in_conf_backup',t,count=1,flags=re.M)
open(p,'w').write(t)
PY
supervisorctl reread >/dev/null; supervisorctl update nox_proposal_promoter; supervisorctl restart nox_proposal_promoter; }
sleep 3; supervisorctl status nox_proposal_promoter; ps -eo args | grep -c "[p]roposal_promoter.py"
cat state/swarm/promoter_status.json | cut -c1-200
