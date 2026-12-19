#!/bin/bash
N=/workspace/nox
{ [ -e /run/nox/STOP ] || [ -e $N/STOP ] || [ -e $N/channel/STOP ]; } && { echo STOP; exit 0; }
I=$(stat -c %i $N/state/nox_manager/fast_backends.lock); echo "lock holders: $(grep -c ":$I " /proc/locks)"
[ "$(grep -c ":$I " /proc/locks)" = 0 ] || { echo "LOCK_HELD - не стартую"; exit 0; }
supervisorctl start nox_model_manager 2>&1 | tail -1; sleep 40; supervisorctl status nox_model_manager
tail -n 4 $N/agent/out/nox_model_manager.err | cut -c1-200; tail -n 2 $N/agent/out/nox_model_manager.log | cut -c1-300
echo "== hourly install"; C=/etc/supervisor/conf.d/nox_k1s_hourly.conf; [ -e $C ] || cp $N/state/lanes_repo/nox-control/k1ch/payload/k1s_hourly.conf $C
supervisorctl reread 2>&1 | tail -1; supervisorctl update nox_k1s_hourly 2>&1 | tail -1; sleep 12; supervisorctl status nox_k1s_hourly; tail -n 12 $N/state/k1s/hourly.log
echo "== ttl readback"; for f in $N/swap/nox_role_think.yaml $N/swap/nox_role_reflex.yaml $N/swap/nox_role_translate.yaml $N/swap/nox_cascade_draft_recovery.yaml; do echo "$(basename $f) $(grep -m1 'ttl:' $f) sha=$(sha256sum $f | cut -c1-12)"; done
echo "== scaler/T5"; grep -h "program:nox_subagents_scaler" -A2 /etc/supervisor/conf.d/*.conf | cut -c1-200
grep -rIl "0\.2287\|0\.1983" $N/state $N/brain $N/logs --include=*.json --include=*.md --include=*.txt --include=*.log -s 2>/dev/null | head -6
