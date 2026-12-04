# slot: READ-ONLY диагностика каскада d3 (один тестовый /chat q=короткий; ничего не меняет)
cd /workspace/nox
for d in 2 3; do
  s=$(date +%s)
  out=$(timeout 280 curl -s -m 270 -o /tmp/d$d.json -w '%{http_code}' -X POST http://127.0.0.1:8790/chat -H 'Content-Type: application/json' -d "{\"q\":\"Сравни кэш Redis и Memcached, коротко.\",\"source\":\"owner\",\"depth\":$d}")
  echo "D$d http=$out t=$(( $(date +%s)-s ))s body=$(head -c 500 /tmp/d$d.json | tr '\n' ' ')"
done
echo "== порты"; for p in 8104 8200 8790 8793 8080 8106 8141 8142 8146 8301 8302 8303 8304 8305 8306 8307 8308 8309; do printf "%s:%s " $p "$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health)"; done; echo
echo "== llama-swap"; supervisorctl status 2>/dev/null | grep -i 'swap\|razum\|brain\|gateway\|web' | head; curl -s -m 3 http://127.0.0.1:8200/running | head -c 400; echo
echo "== swap models"; curl -s -m 3 http://127.0.0.1:8200/v1/models | head -c 600; echo
echo "== лог мозга (хвост)"; ls -t logs/*razum* logs/*brain* logs/*smart* 2>/dev/null | head -3; tail -n 25 $(ls -t logs/*razum* logs/*smart_chat* 2>/dev/null | head -1) 2>/dev/null | cut -c1-240
echo "== конфиг каскада"; grep -n -i 'depth\|8200\|swap\|advis' razum/smart_chat.py 2>/dev/null | grep -i 'timeout\|8200\|swap_url\|ADVISOR' | head -15 | cut -c1-220
