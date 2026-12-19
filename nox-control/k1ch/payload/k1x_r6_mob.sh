#!/bin/bash
D=/tmp/m4k; rm -rf $D; cd /tmp
nice -n 19 git clone -q --depth=1 -b claude/mobile-r4 https://github.com/MSSTXNEWS/nox-helion-pp-private-build $D 2>&1|tail -2
cd $D && git rev-parse --short HEAD
for f in src/mobile.js src/mobile-nav.js src/ai-mobile-sheet.js src/ai-mobile-panel.js src/market/market.js src/market/tiles-data.js sw.js; do node --check $f >/dev/null 2>&1; echo "check $f rc=$?"; done
node tools/design_check.mjs src 2>&1 | tail -c 400; echo "design rc=$?"
for m in manifest.json manifest.webmanifest; do [ -f $m ] && python3 -c "import json;json.load(open('$m'));print('$m json ok')"; done
ls vendor/vad-web/dist vendor/vad-web/ort 2>&1 | head -30
timeout 100 node --test tests/voice 2>&1 | tail -12
cd /tmp; rm -rf $D; echo cleaned
