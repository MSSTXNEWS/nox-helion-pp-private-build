#!/bin/bash
N=/workspace/nox
echo "== 8200"; for u in health v1/models healthz; do echo -n "$u "; curl -s -m 5 -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8200/$u; done; ss -ltnp 2>/dev/null | grep -E ":8200|:8290|:8121" | cut -c1-140
echo "== supervisor"; supervisorctl status 2>&1 | awk '{print $1,$2}' | tr '\n' ';' | cut -c1-2500; echo
echo "== warm"; ls $N/models/warm | head; find $N/models/warm -type f -size +20M | head -5
echo "== nano_lora"; ls $N/models/nano_lora | head
echo "== mm log"; tail -c 700 $N/logs/nox_model_manager*.log 2>/dev/null | tail -8; ls /var/log/supervisor 2>/dev/null | grep -E "model_manager|selfheal" 
echo "== selfheal"; ls -la $N/state/selfheal.off; grep -rn "selfheal.off" $N/organs $N/ops 2>/dev/null --include=*.py | head -5 | cut -c1-200
echo "== flock"; grep -n "flock\|LOCK" $N/organs/model_manager*.py $N/ops/model_manager*.py 2>/dev/null | head -8 | cut -c1-200; find $N -maxdepth 3 -name "*model_manager*" -not -path "*/state/*" 2>/dev/null | head
echo "== conf mm"; cat /etc/supervisor/conf.d/nox_model_manager.conf /etc/supervisor/conf.d/nox_selfheal.conf 2>&1 | head -30
