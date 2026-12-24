#!/bin/bash
# Ставит свежий веб рядом с рабочим (citadel-test), проверяет связь с NOX и печатает ссылку. Главную страницу не трогает.
ROOT=${NOX_ROOT:-/workspace/nox}; R=${NOX_REPO:-$ROOT/state/lanes_repo}; REF=refs/remotes/cl/apk; BASE=${NOX_WEB:-http://127.0.0.1:8091}
for s in STOP channel/STOP state/STOP /run/nox/STOP; do [ -e "$ROOT/$s" ] || [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
git -C "$R" fetch -q --depth=1 origin "+claude/nox-android-apk:$REF" || { echo "git: НЕ скачал"; exit 1; }
D="$ROOT/web/site/citadel-test"; T="$D.new"; mkdir -p "$T" || exit 1
git -C "$R" archive $REF www | tar x --strip-components=1 -C "$T" && [ -f "$T/index.html" ] || { echo "веб: НЕ распакован"; exit 1; }
[ -d "$D" ] && mv "$D" "$D.prev_$(date +%s)"; mv "$T" "$D"; echo "веб установлен: $D"
P=""; for u in /web/citadel-test/index.html /web/site/citadel-test/index.html /citadel-test/index.html; do
  c=$(curl -s -m 5 -o /tmp/nox_web_probe -w '%{http_code}' "$BASE$u"); echo "$u -> $c"; [ "$c" = 200 ] && grep -qi nox /tmp/nox_web_probe && { P=$u; break; }; done
echo "== связь"
echo "статус ядра: $(curl -s -m 25 -w ' | HTTP %{http_code}' $BASE/api/nox/status | tail -c 200)"
echo "чат (проверочный вопрос):"; curl -s -N -m 90 -H 'Content-Type: application/json' -d '{"conversation_id":"claude-check","message":"Ответь одним предложением: ты на связи?","mode":"auto","length":"normal","source":"full"}' -w '\n| HTTP %{http_code} | %{time_total} с\n' $BASE/api/turn | tail -c 500
echo "== ССЫЛКА"
ENVF=${NOX_ENVF:-/etc/environment}
get(){ v="${!1}"; [ -n "$v" ] || v=$(grep -E "^(export )?$1=" "$ENVF" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"'); echo "$v"; }
IP=$(get PUBLIC_IPADDR); PORT=$(get VAST_TCP_PORT_8091)
if [ -z "$P" ]; then echo "веб-сервер не отдаёт новую страницу (пришлите этот снимок)"
elif [ -n "$IP" ] && [ -n "$PORT" ]; then echo "http://$IP:$PORT$P"
else echo "порт 8091 наружу не найден. Откройте ваш обычный адрес NOX и добавьте в конец: $P"
  echo "открытые наружу порты:"; env | grep -E '^VAST_TCP_PORT_' | sed 's/^VAST_TCP_PORT_//' | tr '\n' ' '; echo; fi
echo "== КОНЕЦ"
