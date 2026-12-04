# slot24: обновить раздел /new/ на served-вебе до АКТУАЛЬНОЙ web-live-redesign (round-3, 6387bd7). Только редеплой превью, без перезапуска мозга/моделей. Старую версию сохраняет как new.old (не удаляет).
cd /workspace/nox || exit 0
REPO=https://github.com/MSSTXNEWS/nox-helion-pp-private-build
WD=$(ls -d /workspace/nox/webserve 2>/dev/null | head -1)
[ -d "$WD" ] || WD=$(dirname "$(find /workspace/nox -maxdepth 3 -name index.html 2>/dev/null | grep -iE 'webserve|web-live|rezonans|serve' | head -1)" 2>/dev/null)
[ -d "$WD" ] || WD=/workspace/nox/pub
mkdir -p "$WD"
rm -rf "$WD/new.tmp" 2>/dev/null
git clone --depth 1 -b web-live-redesign "$REPO" "$WD/new.tmp" 2>&1 | tail -1
if [ -f "$WD/new.tmp/index.html" ]; then
  rm -rf "$WD/new.old" 2>/dev/null
  [ -d "$WD/new" ] && mv "$WD/new" "$WD/new.old"
  mv "$WD/new.tmp" "$WD/new"
  echo "/new/ обновлён до round-3 ($(cd "$WD/new" && git rev-parse --short HEAD 2>/dev/null))"
else echo "клон web-live-redesign не удался"; fi
