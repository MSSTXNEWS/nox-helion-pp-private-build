#!/bin/bash
# Removes the hook and package; data in /workspace/nox/soul is KEPT (append-only ledger is never deleted).
ROOT=/workspace/nox; SVC=$ROOT/services/nox_svc
[ -f $SVC/life.py.pre_organism ] && mv $SVC/life.py.pre_organism $SVC/life.py && echo "life.py restored"
rm -rf $SVC/nox_organism_core && echo "package removed"
touch $ROOT/soul/ORGANISM_OFF 2>/dev/null; rm -f $ROOT/soul/ORGANISM_OFF
echo "restart nox_svc_nox_life; soul/ data kept. Quick off without rollback: touch $ROOT/soul/ORGANISM_OFF"
