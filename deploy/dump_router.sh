#!/bin/bash
# Только чтение: вытаскиваем контракт роутера советников (порт, do_POST, провайдеры) + шим.
F=/workspace/nox/router/advisors/advisor_router.py
K=/workspace/nox/router/advisors/keyless_shim.py
OUT=/workspace/nox/logs/router_dump.txt; exec >"$OUT" 2>&1
echo "=== PORT/MAIN ($F) ==="
grep -nE 'HTTPServer|ThreadingHTTPServer|serve_forever|PORT|listen|def main|[^0-9]80[0-9][0-9]' "$F" | head -20
echo; echo "=== do_POST (как запрос идёт к советнику) ==="
awk '/def do_POST/,/^class |def do_GET/' "$F" | head -140
echo; echo "=== PROVIDERS / UPSTREAM / порты ==="
grep -nE 'provider|http://127|upstream|endpoint|base_url|8097|8094|8095|8096|8099|8104|8181|CFG|PROV|routes|MODELS|alias|url\b' "$F" | head -60
echo; echo "=== keyless_shim: порт + цель ==="
grep -nE 'HTTPServer|PORT|listen|http://127|upstream|target|8097|8094|80[0-9][0-9]|def do_POST|provider|alias' "$K" | head -40
echo; echo "=== файлы рядом (конфиги) ==="
ls -la /workspace/nox/router/advisors/ 2>/dev/null | sed 's/^/  /'
echo; echo "=== json-конфиги провайдеров (если есть) ==="
for j in /workspace/nox/router/advisors/*.json /workspace/nox/state/*advisor*.json /workspace/nox/state/*provider*.json; do
  [ -f "$j" ] && { echo "-- $j --"; head -c 1200 "$j"; echo; }
done
echo "=== KONEC ==="
