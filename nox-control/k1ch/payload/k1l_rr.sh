#!/bin/bash
# Адаптер Qwen3-Reranker yes/no: отдельный профиль qwen3rerank4b_yn (без --reranking) на тест-инстансе :8291; в live — только если порядок верен на 3 парах
N=/workspace/nox; P=$N/state/lanes_repo/nox-control/k1ch/payload; C=$N/config/llama-swap-canon-v6.yaml; K=$N/config/llama-swap-l2.candidate.yaml; BK=$N/swap/conf_backup; T=$(date +%s)
LS=$N/bin/llama-swap_284/llama-swap; LB=$N/bin/llama-server
cp $C $K; grep -q qwen3rerank4b_yn $K || cat >> $K <<Y
  qwen3rerank4b_yn:
    ttl: 30
    cmd: $LB --host 127.0.0.1 --port \${PORT} -m $N/models/memory/qwen3-reranker-4b/Qwen3-Reranker-4B.Q4_K_M.gguf -ngl 0 -c 4096 --parallel 1 -t 4
Y
$LS -config $K -listen 127.0.0.1:8291 > $N/state/k1l/ls_test2.log 2>&1 & TP=$!
sleep 4
python3 $P/k1l_rr.py http://127.0.0.1:8291 | tee $N/state/k1l/rr_smoke.txt
kill $TP; sleep 1
if grep -q "^ORDER_OK" $N/state/k1l/rr_smoke.txt; then
  cp -a $C $BK/llama-swap-canon-v6.yaml.bak_k1l2_$T; cp $K $C; supervisorctl restart nox_llama_swap; sleep 6
  H=$(curl -s -m 5 -o /dev/null -w %{http_code} http://127.0.0.1:8290/v1/models); echo "live=$H"
  [ "$H" != 200 ] && { cp $BK/llama-swap-canon-v6.yaml.bak_k1l2_$T $C; supervisorctl restart nox_llama_swap; echo ROLLBACK; }
else echo "RERANK_NOT_CONNECTED"; fi
