#!/bin/bash
# Removes the mind hook + extras package. Data in state/mind and soul/ is KEPT. Quick off without rollback: touch /workspace/nox/soul/MIND_OFF
ROOT=/workspace/nox; SVC=$ROOT/services/nox_svc
[ -f $SVC/life.py.pre_mind ] && mv $SVC/life.py.pre_mind $SVC/life.py && echo "life.py restored (pre_mind)"
rm -rf $SVC/nox_organism_core/extras && echo "extras removed"
echo "restart nox_svc_nox_life; data kept"
