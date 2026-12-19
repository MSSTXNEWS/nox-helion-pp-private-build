#!/bin/bash
cd /workspace/nox; [ -e channel/STOP ] && { echo STOP; exit 0; }
cp /workspace/nox/swap/conf_backup/nox_proposal_promoter.conf /etc/supervisor/conf.d/nox_proposal_promoter.conf && grep ^command= /etc/supervisor/conf.d/nox_proposal_promoter.conf
supervisorctl reread >/dev/null; supervisorctl update nox_proposal_promoter; supervisorctl restart nox_proposal_promoter
sleep 20; supervisorctl status nox_proposal_promoter; cut -c1-220 state/swarm/promoter_status.json | tr '\n' ' '
