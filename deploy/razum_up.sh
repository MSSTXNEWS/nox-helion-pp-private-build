#!/bin/bash
# Канонично поднять мозг razum: АБСОЛЮТНЫЙ python, тело :8104, VRAM-бюджет под консилиум, свежий код, вотчдог 24/7, лог.
cd /workspace/nox 2>/dev/null || exit 1
mkdir -p logs ops
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=$(command -v python3)
export NOX_BODY_URL="${NOX_BODY_URL:-http://127.0.0.1:8104}"
export NOX_VRAM_GB="${NOX_VRAM_GB:-200}"
export NOX_ADVISOR_DEADLINE="${NOX_ADVISOR_DEADLINE:-220}"
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
# синхронизировать ВСЕ модули мозга из GitHub (иначе обновлённый smart_chat не найдёт router и др.)
cp -f control_repo/deploy/razum/*.py "$RZDIR/" 2>/dev/null
echo "синхронизировано модулей мозга: $(ls control_repo/deploy/razum/*.py 2>/dev/null | wc -l)"
echo "PY=$PY  RZDIR=$RZDIR  NOX_BODY_URL=$NOX_BODY_URL  NOX_VRAM_GB=$NOX_VRAM_GB"
# убить старый кривой вотчдог (мог рестартить с относительным venv/bin/python)
[ -f ops/wd.pid ] && kill "$(cat ops/wd.pid)" 2>/dev/null
pkill -f 'ops/wd.sh' 2>/dev/null
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_BODY_URL="$NOX_BODY_URL" NOX_VRAM_GB="$NOX_VRAM_GB" NOX_ADVISOR_DEADLINE="$NOX_ADVISOR_DEADLINE" nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
for i in $(seq 1 12); do sleep 3; curl -s -m5 localhost:8790/health 2>/dev/null | grep -q '"ok"' && break; done
echo "HEALTH:"; curl -s -m8 localhost:8790/health; echo
echo "--- razum.log (последние строки) ---"; tail -14 /workspace/nox/logs/razum.log
# вотчдог 24/7 с АБСОЛЮТНЫМ python и env
cat > ops/wd.sh <<WD
#!/bin/bash
PY="$PY"; RZDIR="$RZDIR"
export NOX_BODY_URL="$NOX_BODY_URL"; export NOX_VRAM_GB="$NOX_VRAM_GB"; export NOX_ADVISOR_DEADLINE="$NOX_ADVISOR_DEADLINE"
while true; do
  curl -s -m5 localhost:8790/health 2>/dev/null | grep -q '"ok"' || ( cd "\$RZDIR" && nohup "\$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
  curl -s -o /dev/null -m5 localhost:8080/ 2>/dev/null || bash /workspace/nox/control_repo/deploy/serve_web_8080.sh >/dev/null 2>&1
  sleep 25
done
WD
chmod +x ops/wd.sh
nohup bash ops/wd.sh > logs/wd.log 2>&1 &
echo $! > ops/wd.pid
echo "ВОТЧДОГ pid $(cat ops/wd.pid) — держит мозг и веб 24/7"
echo "RAZUM_UP_DONE"
