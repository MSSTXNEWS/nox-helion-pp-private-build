#!/bin/bash
# только чтение: тела, модель советника, каскад
W=/workspace/nox/web/pkg/server/web_server.py
echo "-- llama-server: порт, слои GPU, модель"
ps -eo args | grep '[l]lama-server ' | sed -E 's/.*--port ([0-9]+).* -m ([^ ]+).*-ngl ([0-9]+).*/\1 ngl=\3 \2/' | awk '{n=split($3,a,"/"); print $1,$2,a[n]}' | sort -n
echo "-- маршруты советника/подсказок в веб-сервере"
grep -noE '"/(api|v7|live)/[a-z0-9_/.-]*(advis|suggest|draft|cascade|council)[a-z0-9_/.-]*"' $W | head -12
grep -nE 'ADVIS|8128|8126|:6100|def _turn_models|MODELS? *=' $W | cut -c1-170 | head -25
echo "-- статус"; curl -s -m 8 127.0.0.1:8091/api/nox/status | head -c 900; echo
for p in 6100 6020 8104 8126 8128; do s=$(date +%s.%N); r=$(curl -s -m 25 127.0.0.1:$p/v1/chat/completions -H 'Content-Type: application/json' -d '{"messages":[{"role":"user","content":"Ответь одним словом: столица России?"}],"max_tokens":12}' | grep -oE '"content":"[^"]{0,60}' | cut -c12-); echo "$p $(echo "$(date +%s.%N)-$s"|bc)с $r"; done
