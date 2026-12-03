#!/bin/bash
# Канонично поднять мозг razum: тело напрямую :8104, VRAM-бюджет под консилиум, свежий код, вотчдог 24/7, показать лог.
cd /workspace/nox 2>/dev/null || exit 1
mkdir -p logs ops
export NOX_BODY_URL="${NOX_BODY_URL:-http://127.0.0.1:8104}"
export NOX_VRAM_GB="${NOX_VRAM_GB:-200}"          # советники свопаются через RAM — зовём всех
export NOX_ADVISOR_DEADLINE="${NOX_ADVISOR_DEADLINE:-220}"
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
# свежий код мозга в живую папку
for f in common.py smart_chat.py; do [ -f "control_repo/deploy/razum/$f" ] && cp -f "control_repo/deploy/razum/$f" "$RZDIR/$f" 2>/dev/null; done
echo "RZDIR=$RZDIR  NOX_BODY_URL=$NOX_BODY_URL  NOX_VRAM_GB=$NOX_VRAM_GB"
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_BODY_URL="$NOX_BODY_URL" NOX_VRAM_GB="$NOX_VRAM_GB" NOX_ADVISOR_DEADLINE="$NOX_ADVISOR_DEADLINE" nohup python3 razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
# ждём старт (импорты torch/transformers ~15-25с)
for i in 1 2 3 4 5 6 7 8 9 10; do sleep 3; curl -s -m5 localhost:8790/health 2>/dev/null | grep -q '"ok"' && break; done
echo "HEALTH:"; curl -s -m8 localhost:8790/health; echo
echo "--- razum.log (последние строки; если не поднялся — тут причина) ---"
tail -14 /workspace/nox/logs/razum.log
# вотчдог 24/7 с теми же env
cat > ops/wd.sh <<WD
#!/bin/bash
cd /workspace/nox 2>/dev/null || exit 0
export NOX_BODY_URL="$NOX_BODY_URL"; export NOX_VRAM_GB="$NOX_VRAM_GB"; export NOX_ADVISOR_DEADLINE="$NOX_ADVISOR_DEADLINE"
RZDIR="$RZDIR"
while true; do
  curl -s -m5 localhost:8790/health 2>/dev/null | grep -q '"ok"' || ( cd "\$RZDIR" && NOX_BODY_URL="\$NOX_BODY_URL" NOX_VRAM_GB="\$NOX_VRAM_GB" NOX_ADVISOR_DEADLINE="\$NOX_ADVISOR_DEADLINE" nohup python3 razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
  curl -s -o /dev/null -m5 localhost:8080/ 2>/dev/null || bash /workspace/nox/control_repo/deploy/serve_web_8080.sh >/dev/null 2>&1
  sleep 25
done
WD
chmod +x ops/wd.sh
[ -f ops/wd.pid ] && kill "$(cat ops/wd.pid)" 2>/dev/null
nohup bash ops/wd.sh > logs/wd.log 2>&1 &
echo $! > ops/wd.pid
echo "ВОТЧДОГ pid $(cat ops/wd.pid) — держит мозг и веб 24/7"
echo "RAZUM_UP_DONE"
