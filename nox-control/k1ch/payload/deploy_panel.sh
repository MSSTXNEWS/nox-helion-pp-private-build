#!/bin/bash
# NOX web panel deploy («Резонанс»): размещение панели на K1 ТОЛЬКО как новой папки web/site/panel/.
# Существующие страницы сайта не трогаются. Без kill/restart. Запросы только на 127.0.0.1.
# Удалений нет: прежняя панель уходит в panel.prev.<ts>, неудачная сборка/замена — в staging/panel_failed/<ts>/.
# Режимы: без аргументов = deploy; --rollback = вернуть panel.prev.*; --promote = замена главной страницы сайта
#         (только NOX_ROLE=leader и NOX_NODE=K1).
set -u
export LC_ALL=C.UTF-8
ROOT=${NOX_ROOT:-/workspace/nox}; ST=$ROOT/staging; WEB=$ROOT/web/site; PANEL=$WEB/panel
SRC=${PANEL_SRC:-$(dirname "$(readlink -f "$0")")}
PORT=${NOX_PANEL_PORT:-8091}
URL=${NOX_PANEL_URL:-http://127.0.0.1:$PORT/web/panel/panel.html}
SITE_URL=${NOX_SITE_URL:-http://127.0.0.1:$PORT/web/}
MIN_FREE=$((23*1024*1024*1024))
MODE=deploy
case "${1:-}" in
  "") ;;
  --rollback) MODE=rollback ;;
  --promote) MODE=promote ;;
  *) echo "usage: $0 [--rollback|--promote]"; exit 2 ;;
esac
TS=$(date -u +%Y%m%dT%H%M%SZ); REASON=""; HTTP=""; PREV=""
mkdir -p "$ST/receipts"

# квитанция: $1 PASS|FAIL, $2 причина
receipt(){
  python3 -I -c 'import json,sys; a=sys.argv; print(json.dumps({"kind":"web_panel_"+a[1],"status":a[2],"reason":a[3],"ts":a[4],"panel":a[5],"http":a[6],"prev":a[7]}, ensure_ascii=False))' \
    "$MODE" "$1" "$2" "$TS" "$PANEL" "$HTTP" "$PREV" > "$ST/receipts/WEB-$TS.json"
  cat "$ST/receipts/WEB-$TS.json"; echo
}
fail(){ receipt FAIL "$1"; echo "FAIL: $1"; exit 1; }

stop_check(){ for s in "$ROOT/state/STOP" "$ST/STOP"; do [ -e "$s" ] && fail "STOP:$s"; done; }

# отложенная карантинная папка: ничего не удаляется, только перенос в staging
quarantine(){ mkdir -p "$ST/panel_failed/$TS" && mv "$1" "$ST/panel_failed/$TS/$(basename "$1")"; }

# до сборки (fail сразу) и после сборки (убрать panel.new в карантин)
bail(){ [ -e "$WEB/panel.new" ] && quarantine "$WEB/panel.new"; fail "$1"; }

http_ok(){ HTTP=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$1" 2>/dev/null); [ "$HTTP" = 200 ]; }

# снимок файлов верхнего уровня сайта: проверка, что существующие страницы не тронуты
snapshot(){ find "$WEB" -maxdepth 1 -type f -print0 2>/dev/null | sort -z | xargs -0 -r sha256sum; }

# проверка сборки: внешние src/href/url, запрещённые слова (только файлы верхнего уровня, vendor не трогаем)
verify(){
  local N=$1 hit
  hit=$(find "$N" -maxdepth 1 -type f \( -name '*.html' -o -name '*.css' -o -name '*.js' \) -print0 \
        | xargs -0 -r grep -lE '(src|href)[[:space:]]*=[[:space:]]*["'"'"']?https?://|(@import|url\()[[:space:]]*["'"'"']?https?://' 2>/dev/null)
  [ -n "$hit" ] && { REASON="external_http_ref:$(basename "$(echo "$hit" | head -1)")"; return 1; }
  hit=$(find "$N" -maxdepth 1 -type f \( -name '*.html' -o -name '*.css' -o -name '*.js' \) -print0 \
        | xargs -0 -r grep -liE 'цена|магазин|₽' 2>/dev/null)
  [ -n "$hit" ] && { REASON="forbidden_word:$(basename "$(echo "$hit" | head -1)")"; return 1; }
  # studios2: только подгружаемые ресурсы (src, @import, url); ссылки <a href> на авторов карт разрешены
  if [ -d "$N/studios2" ]; then
    hit=$(find "$N/studios2" -maxdepth 1 -type f \( -name '*.html' -o -name '*.css' -o -name '*.js' \) -print0 \
          | xargs -0 -r grep -lE '(<[^>]*[[:space:]]src[[:space:]]*=[[:space:]]*["'"'"']?https?://|<link[^>]*href[[:space:]]*=[[:space:]]*["'"'"']?https?://|(@import|url\()[[:space:]]*["'"'"']?https?://)' 2>/dev/null)
    [ -n "$hit" ] && { REASON="external_http_ref:studios2/$(basename "$(echo "$hit" | head -1)")"; return 1; }
  fi
  return 0
}

# вернуть прежнюю панель: текущую — в карантин, prev — на место
restore_prev(){
  if [ -e "$PANEL" ]; then quarantine "$PANEL" || return 1; fi
  if [ -n "$1" ]; then mv "$1" "$PANEL" || return 1; fi
  return 0
}

do_deploy(){
  stop_check
  [ -d "$WEB" ] || fail "no_site_dir:$WEB"
  [ -e "$WEB/panel.new" ] && fail "panel.new_exists_manual_check"
  [ -f "$SRC/panel.html" ] || fail "no_panel_html:$SRC"
  [ -d "$SRC/vendor" ] || fail "no_vendor_dir:$SRC"

  # сборка во временную папку panel.new
  local N=$WEB/panel.new f
  mkdir "$N" || fail "mkdir_panel.new"
  for f in "$SRC"/*; do
    [ -f "$f" ] && case "$(basename "$f")" in SHA256SUMS|*.sh|*.py|*.md|*.log) ;; *) cp "$f" "$N/" || bail "copy:$f";; esac
  done
  cp -r "$SRC/vendor" "$N/" || bail "copy:vendor"

  # studios2 (библиотека, HUD, пульт, студии): страницы и данные верхнего уровня + media, vendor, tpl
  if [ -d "$SRC/studios2" ]; then
    mkdir "$N/studios2" || bail "mkdir_studios2"
    for f in "$SRC"/studios2/*; do
      [ -f "$f" ] && case "$(basename "$f")" in SHA256SUMS|*.sh|*.py|*.md|*.log) ;; *) cp "$f" "$N/studios2/" || bail "copy:$f";; esac
    done
    for f in media vendor tpl; do
      [ -d "$SRC/studios2/$f" ] && { cp -r "$SRC/studios2/$f" "$N/studios2/" || bail "copy:studios2/$f"; }
    done
  fi

  # свободное место после копирования
  local payload avail
  payload=$(du -sb "$N" | cut -f1)
  avail=$(df -PB1 "$ROOT" | awk 'NR==2{print $4}')
  [ -n "$avail" ] || bail "df_failed"
  [ $((avail - payload)) -ge $MIN_FREE ] || bail "ssd_reserve free_after_copy=$(( (avail-payload)/1073741824 ))GiB<23GiB"

  verify "$N" || bail "$REASON"
  (cd "$N" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS) || bail "sha256sums"

  # атомарная замена: старая -> panel.prev.<ts>, новая -> panel
  local before; before=$(snapshot)
  if [ -e "$PANEL" ]; then
    PREV=$WEB/panel.prev.$TS
    mv "$PANEL" "$PREV" || bail "move_old_to_prev"
  fi
  if ! mv "$N" "$PANEL"; then
    [ -n "$PREV" ] && mv "$PREV" "$PANEL"
    PREV=""; bail "move_new_into_place"
  fi

  # проверка HTTP и неизменности страниц сайта; при сбое — автооткат
  local why=""
  if ! http_ok "$URL"; then why="http_${HTTP}_rolled_back"
  elif [ "$(snapshot)" != "$before" ]; then why="site_pages_changed_rolled_back"; fi
  if [ -n "$why" ]; then
    restore_prev "$PREV" || fail "rollback_failed_manual_check"
    fail "$why"
  fi
  receipt PASS "placed"
  exit 0
}

do_rollback(){
  stop_check
  local prev; prev=$(ls -1d "$WEB"/panel.prev.* 2>/dev/null | sort | tail -1)
  [ -n "$prev" ] || fail "no_panel_prev_to_restore"
  PREV=$prev
  restore_prev "$prev" || fail "rollback_move_failed"
  if http_ok "$URL"; then receipt PASS "restored_prev"; exit 0; fi
  fail "restored_but_http_${HTTP}"
}

do_promote(){
  stop_check
  [ "${NOX_ROLE:-}" = leader ] || fail "promote_refused:NOX_ROLE=${NOX_ROLE:-unset}"
  [ "${NOX_NODE:-}" = K1 ] || fail "promote_refused:NOX_NODE=${NOX_NODE:-unset}"
  [ -f "$PANEL/panel.html" ] || fail "no_deployed_panel"

  # главная страница: panel.html с путями ./ -> ./panel/ ; старая index.html -> index.html.prev.<ts>
  local idx=$WEB/index.html NEW=$WEB/index.new.$TS BAK=$WEB/index.html.prev.$TS
  sed -e 's#href="\./#href="./panel/#g' -e 's#src="\./#src="./panel/#g' "$PANEL/panel.html" > "$NEW" || fail "build_index"
  if grep -qiE 'цена|магазин|₽' "$NEW"; then mkdir -p "$ST/panel_failed/$TS"; mv "$NEW" "$ST/panel_failed/$TS/"; fail "forbidden_word_in_index"; fi
  local had=0
  if [ -e "$idx" ]; then mv "$idx" "$BAK" || { mv "$NEW" "$ST/panel_failed/$TS/" 2>/dev/null; fail "move_index_to_prev"; }; had=1; fi
  if ! mv "$NEW" "$idx"; then [ $had = 1 ] && mv "$BAK" "$idx"; fail "move_new_index"; fi
  PREV=$BAK
  if http_ok "$SITE_URL"; then receipt PASS "main_page_replaced"; exit 0; fi
  quarantine "$idx"; [ $had = 1 ] && mv "$BAK" "$idx"
  fail "promote_http_${HTTP}_rolled_back"
}

case $MODE in
  deploy) do_deploy ;;
  rollback) do_rollback ;;
  promote) do_promote ;;
esac
