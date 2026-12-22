#!/bin/bash
R=/workspace/nox; ST=$R/staging
echo "== PORTS"; for p in 8091 8081 8200 8290 8104 8111 8112; do printf "%s " $p; curl -s -m 3 -o /dev/null -w "%{http_code}\n" http://127.0.0.1:$p/health; done
echo "== MODELS litellm"; curl -s -m 5 http://127.0.0.1:8200/v1/models | head -c 700; echo
echo "== MODELS llama-swap"; curl -s -m 5 http://127.0.0.1:8290/v1/models | head -c 700; echo
echo "== RUNNING llama-swap"; curl -s -m 5 http://127.0.0.1:8290/running | head -c 600; echo
echo "== TURN"; curl -s -m 60 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -d '{"conversation_id":"probe_cl_1","text":"ответь одним словом: готов?","message":"ответь одним словом: готов?"}' | head -c 1500; echo
echo "== SITE pages"; ls $R/web/site | head -40
echo "== grep UI"; grep -rlE "блокнот|датчик|каскад" $R/web/site --include=*.html 2>/dev/null | head -10
echo "== api/turn usage"; grep -rhoE "api/(turn|[a-z_/-]+)" $R/web/site --include=*.js --include=*.html 2>/dev/null | sort | uniq -c | sort -rn | head -15
echo "== SWARM procs"; ps -eo pid,etimes,pcpu,args | grep -E "selfloop|swarm|roy|fetch_integrate|tuner|sysbus|governor|orch" | grep -v grep | cut -c1-150 | head -20
echo "== receipts last 10 min"; find $ST/receipts -type f -mmin -10 2>/dev/null | wc -l; ls -t $ST/receipts 2>/dev/null | head -5
echo "== needs/proposals"; ls $ST/needs 2>/dev/null | wc -l; ls $ST/proposals 2>/dev/null | wc -l
echo "== route/tuner"; cat $ST/state/route.json 2>/dev/null | head -c 600; tail -3 $ST/selfloop/tuner.log 2>/dev/null; ls $ST/selfloop | head -20
echo "== body_state"; head -c 500 $R/state/body_state.json 2>/dev/null || head -c 500 $ST/state/body_state.json 2>/dev/null; echo
echo "== v7 states"; for n in act_queue organs_status phase presence selfstate thoughts traits mood; do printf "%s " $n; curl -s -m 4 -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8091/v7/state/$n; done
echo "== status"; curl -s -m 5 http://127.0.0.1:8091/api/nox/status | head -c 500; echo
