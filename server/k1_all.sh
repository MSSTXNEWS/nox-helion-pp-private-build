#!/bin/bash
# Всё одним запуском (владелец или заместитель-лидер на K1). Ничего не удаляет.
ROOT=${NOX_ROOT:-/workspace/nox}; R=${NOX_REPO:-$ROOT/state/lanes_repo}; B=claude/nox-android-apk
for s in STOP channel/STOP state/STOP; do [ -e "$ROOT/$s" ] && { echo "СТОП: $s"; exit 1; }; done
git -C "$R" fetch -q --depth=1 origin "+$B:refs/remotes/cl/apk" || { echo "FETCH=FAIL"; exit 1; }
echo "== 1. статус"
for p in 8104 8122 8190 8091; do echo "$p=$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health)"; done
nvidia-smi --query-gpu=memory.used,memory.free,utilization.gpu --format=csv,noheader 2>/dev/null
echo "== 2. BODY :8104"
git -C "$R" show refs/remotes/cl/apk:server/fix_body8104.py | NOX_ROOT="$ROOT" python3 -; BODY=$?
echo "== 3. тестовый веб"
D="$ROOT/web/site/citadel-test"; WEB=0
if [ -e "$D" ]; then echo "папка уже есть, не перезаписываю: $D"
else mkdir -p "$D" && git -C "$R" archive refs/remotes/cl/apk www | tar x --strip-components=1 -C "$D" --exclude=www/sw.js; WEB=$?; fi
echo "== КВИТАНЦИЯ body_rc=$BODY web_rc=$WEB commit=$(git -C "$R" rev-parse --short refs/remotes/cl/apk) index=$([ -f "$D/index.html" ] && echo yes || echo no)"
