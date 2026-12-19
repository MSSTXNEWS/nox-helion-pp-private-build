#!/bin/bash
cd /workspace/nox/agent/nox_ops/subagents
ls | tr '\n' ' '; echo
grep -nE '^(MAX_WORKERS|USEFUL|LOGICAL|EXECUTOR|D |D=|CPU|RAM|[A-Z_]+ *= *(int|float|os\.environ))' common.py config.py 2>/dev/null | head -40 | cut -c1-200
grep -nE 'import|C =' scaler.py | head -8 | cut -c1-160
sed -n 205,240p scaler.py | cut -c1-190
ls /workspace/nox/state/subagents 2>/dev/null | head -12 | tr '\n' ' '; echo
cat /workspace/nox/state/subagents/scaler*.json 2>/dev/null | head -c 1500
echo; cat /etc/supervisor/conf.d/nox_pod_0.conf | head -3 | cut -c1-220; cat /etc/supervisor/conf.d/nox_subagents.conf | head -3 | cut -c1-200
