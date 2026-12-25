#!/bin/bash
# Запускает черновики роя в фоне (если ещё не идут) и показывает счётчик.
cd /workspace/nox || exit 1; R=state/lanes_repo
mkdir -p staging/drafts; git -C $R show refs/remotes/cl/apk:server/swarm_drafts.py > staging/drafts/_swarm_drafts.py || exit 1
pgrep -f "[_]swarm_drafts.py" >/dev/null || { env -u NOX_ROLE -u NOX_NODE NOX_ROOT=/workspace/nox nohup nice -n 19 python3 staging/drafts/_swarm_drafts.py >staging/drafts/_log.txt 2>&1 </dev/null & }
sleep 90
cat staging/drafts/_log.txt; cat staging/drafts/_status.json; echo
echo "файлов: $(ls staging/drafts/*.py 2>/dev/null | grep -vc /_)"; ls staging/drafts | grep -i '^gxi' | head -5
nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader
curl -s -N -m 40 -H 'Content-Type: application/json' -d '{"conversation_id":"claude-check","message":"Ответь одним предложением: ты на связи?","mode":"auto","length":"normal","source":"full"}' http://127.0.0.1:8091/api/turn | grep -E '"(delta|error|done)"' | tail -4 | cut -c1-260
