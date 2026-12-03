#!/bin/bash
# Поднять мозг razum (тело напрямую :8104) и вотчдог, который держит его 24/7. Показать лог. Идемпотентно.
cd /workspace/nox 2>/dev/null || exit 1
mkdir -p logs ops
export NOX_BODY_URL="${NOX_BODY_URL:-http://127.0.0.1:8104}"
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
[ -f control_repo/deploy/razum/common.py ] && cp -f control_repo/deploy/razum/common.py "$RZDIR/common.py" 2>/dev/null
echo "RZDIR=$RZDIR  NOX_BODY_URL=$NOX_BODY_URL"
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_BODY_URL="$NOX_BODY_URL" nohup python3 razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
echo "HEALTH:"; curl -s -m10 localhost:8790/health; echo
echo "--- razum.log (последние строки; если мозг падает — тут причина) ---"
tail -12 /workspace/nox/logs/razum.log
# вотчдог: держит мозг 24/7 (без pkill по имени, маркер-файл)
cat > ops/wd.sh <<'WD'
#!/bin/bash
cd /workspace/nox 2>/dev/null || exit 0
export NOX_BODY_URL=http://127.0.0.1:8104
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
while true; do
  curl -s -m5 localhost:8790/health 2>/dev/null | grep -q '"ok"' || ( cd "$RZDIR" && NOX_BODY_URL=http://127.0.0.1:8104 nohup python3 razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
  curl -s -o /dev/null -m5 localhost:8080/ 2>/dev/null || bash /workspace/nox/control_repo/deploy/serve_web_8080.sh >/dev/null 2>&1
  sleep 20
done
WD
chmod +x ops/wd.sh
[ -f ops/wd.pid ] && kill "$(cat ops/wd.pid)" 2>/dev/null
nohup bash ops/wd.sh > logs/wd.log 2>&1 &
echo $! > ops/wd.pid
echo "ВОТЧДОГ pid $(cat ops/wd.pid) — держит мозг и веб 24/7"
echo "RAZUM_UP_DONE"
