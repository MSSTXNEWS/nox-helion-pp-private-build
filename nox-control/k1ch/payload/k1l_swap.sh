#!/bin/bash
# k1l: добавить профили в llama-swap :8290 (canon-v6) -> бэкап, кандидат, проверка на :8291, применить, health, smoke, REGISTRY (append-only)
N=/workspace/nox; C=$N/config/llama-swap-canon-v6.yaml; K=$N/config/llama-swap-l1.candidate.yaml; BK=$N/swap/conf_backup; T=$(date +%s)
LS=$N/bin/llama-swap_284/llama-swap; LB=$N/bin/llama-server
M=$N/models
cp -a $C $BK/llama-swap-canon-v6.yaml.bak_k1l_$T
python3 - <<P
import re
c=open("$C").read().rstrip("\n")+"\n"
add={
"qwen3embed4b":"-m $M/memory/qwen3-embed-4b/Qwen3-Embedding-4B-Q4_K_M.gguf --embedding --pooling last -ngl 0 -c 4096 -b 2048 -ub 2048 --parallel 1 -t 4",
"qwen3rerank4b":"-m $M/memory/qwen3-reranker-4b/Qwen3-Reranker-4B.Q4_K_M.gguf --reranking -ngl 0 -c 4096 -b 2048 -ub 2048 --parallel 1 -t 4",
"coderankembed":"-m $M/memory/coderankembed-gguf/coderankembed-q8_0.gguf --embedding -ngl 0 -c 2048 -b 2048 -ub 2048 --parallel 1 -t 4",
}
import os
for k,v in add.items():
    if re.search(r"^  "+k+":",c,re.M): continue
    c+=f"  {k}:\n    ttl: 30\n    cmd: $LB --host 127.0.0.1 --port \${{PORT}} {v}\n"
open("$K","w").write(c)
P
echo "== candidate"; tail -12 $K | cut -c1-200
# проверка кандидата на :8291
$LS -config $K -listen 127.0.0.1:8291 > $N/state/k1l/ls_test.log 2>&1 & TP=$!
sleep 4; echo "test /v1/models: $(curl -s -m 5 http://127.0.0.1:8291/v1/models | python3 -c 'import sys,json;print([m["id"] for m in json.load(sys.stdin)["data"]])')"
echo "== smoke on :8291"
curl -s -m 100 http://127.0.0.1:8291/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"qwen3embed4b","input":["привет, мир","hello world"]}' > $N/state/k1l/smoke_emb.json; python3 -c "
import json;d=json.load(open('$N/state/k1l/smoke_emb.json'));print('emb dims',[len(x['embedding']) for x in d['data']])" 2>&1 | tail -1
curl -s -m 100 http://127.0.0.1:8291/v1/rerank -H 'Content-Type: application/json' -d '{"model":"qwen3rerank4b","query":"столица России","documents":["Москва — столица России","Яблоки растут на деревьях"]}' > $N/state/k1l/smoke_rr.json; head -c 300 $N/state/k1l/smoke_rr.json; echo
kill $TP 2>/dev/null; sleep 2; pkill -f "llama-swap_284/llama-swap -config $K" 2>/dev/null
# применить только если smoke дал эмбеддинги
if python3 -c "import json;d=json.load(open('$N/state/k1l/smoke_emb.json'));assert len(d['data'])==2" 2>/dev/null; then
  cp $K $C; supervisorctl restart nox_llama_swap; sleep 6
  H=$(curl -s -m 5 -o /dev/null -w %{http_code} http://127.0.0.1:8290/v1/models); echo "live :8290 models=$H"
  if [ "$H" != "200" ]; then cp $BK/llama-swap-canon-v6.yaml.bak_k1l_$T $C; supervisorctl restart nox_llama_swap; sleep 5; echo "ROLLBACK $(curl -s -m 5 -o /dev/null -w %{http_code} http://127.0.0.1:8290/v1/models)"; fi
  for p in 8200 8121 8081; do echo "health $p $(curl -s -m 4 -o /dev/null -w %{http_code} http://127.0.0.1:$p/health)"; done
else echo "SMOKE_FAIL: не применяю"; fi
