# slot: READ-ONLY диагностика 404 чата (POST-пробы + JS-пути фронта + адаптер). Ничего не меняет.
cd /workspace/nox
echo "== web_branch: $(cat state/web_branch 2>/dev/null | head -1)"; git -C webserve log --oneline -1 2>/dev/null
echo "== процессы веба"; ps -eo pid,etimes,args | grep -E '[n]ox_web80|[n]ox_web_proxy|[w]eb_bridge|[g]ateway' | cut -c1-200 | head
echo "== слушатели"; ss -ltnp 2>/dev/null | grep -E ':(8080|8790|8791|8793|8780)\b' | cut -c1-140
Q='{"message":"Ответь одним словом: проверка","q":"Ответь одним словом: проверка","mode":"think","depth":2,"cid":"probe404","source":"owner"}'
p(){ printf "%s %s -> " "$1" "$2"; curl -s -m 120 -X "$1" -H 'Content-Type: application/json' -d "$Q" -o /tmp/p.out -w '%{http_code}' "$2"; echo " $(head -c 160 /tmp/p.out | tr '\n' ' ')"; }
for u in http://127.0.0.1:8080/api/turn http://127.0.0.1:8080/v7/chat http://127.0.0.1:8080/api/chat http://127.0.0.1:8080/chat http://127.0.0.1:8790/chat http://127.0.0.1:8793/chat http://127.0.0.1:8793/api/turn http://127.0.0.1:8793/v1/chat/completions; do p POST $u; done
for u in http://127.0.0.1:8080/ http://127.0.0.1:8080/v7/health http://127.0.0.1:8793/health; do printf "GET %s -> %s\n" $u "$(curl -s -m 10 -o /dev/null -w '%{http_code}' $u)"; done
echo "== пути API в JS фронта (живой webroot)"
W=$(ls -d webserve/dist webserve 2>/dev/null | head -1); echo "WEBROOT=$W"
grep -rhoE "[\"'\`](/(api|v7|chat|stream|v1)[A-Za-z0-9_/.-]*)" $W --include=*.js --include=*.html 2>/dev/null | tr -d "\"'\`" | sort | uniq -c | sort -rn | head -30
echo "== нижний предел: публичный домен/туннель"; grep -rIl 'trycloudflare\|nox_tunnel\|cloudflared' state/*.json ops/*.sh 2>/dev/null | head -3
echo "== хвост лога адаптера"; tail -n 8 logs/nox_web8080*.log logs/web*.log 2>/dev/null | cut -c1-220
