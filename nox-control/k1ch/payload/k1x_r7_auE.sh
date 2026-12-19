#!/bin/bash
N=/workspace/nox; echo "## 1 REGISTRY"; head -c 2200 $N/features/REGISTRY.json; echo; ls -la $N/features | head -30
for d in $N/features/*/; do echo "$d: $(ls $d | head -12 | tr '\n' ' ')"; done | head -30
echo "## 2"; supervisorctl status | awk '{print $1,$2}' | head -80; ss -ltnp | awk '{print $4,$6}' | head -50
echo "## 3"; for p in 8200 8290 8121 8082 8096 8500 8104 18992; do echo "$p $(curl -s -m3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health) $(curl -s -m3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/)"; done
echo "## 4"; ls $N/state | head -120 | tr '\n' ' '; ls $N/state/*role* $N/*role* 2>/dev/null | head
echo "## 5"; ls $N/deploy 2>/dev/null | grep -i -E 'role|роли|91' | head; ls $N/state | grep -i -E 'role|роли|91'
echo "## 6"; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; df -h /workspace | tail -1; ls -la $N/models | head -40
echo "## 7"; ls $N/state/design_stage 2>&1 | head -30; ls $N/state/lanes_repo/nox-control/k1ch/payload | wc -l
