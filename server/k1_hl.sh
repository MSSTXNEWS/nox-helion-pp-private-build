cd /workspace/nox
cat web/site/rz/health.json; echo
curl -s -o /dev/null -w 'page=%{http_code} ' http://127.0.0.1:8091/web/rz/
curl -s -m 90 -o /tmp/k1_hl.out -w 'turn=%{http_code} %{time_total}s bytes=%{size_download}\n' -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -H 'Origin: http://127.0.0.1:8091' -d '{"conversation_id":"qa-hl","message":"сколько будет 2+2","mode":"instant","length":"normal"}'
curl -s -o /dev/null -m 3 -w 'p8200=%{http_code}\n' http://127.0.0.1:8200/health/liveliness
