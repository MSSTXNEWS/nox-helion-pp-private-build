#!/bin/bash
export PATH=/workspace/nox/state/k1x_build/node/bin:$PATH
D=/tmp/m4k; rm -rf $D; cd /tmp
nice -n 19 git clone -q --depth=1 -b ${1:-claude/mobile-r4} https://github.com/MSSTXNEWS/nox-helion-pp-private-build $D 2>&1|tail -2
cd $D && git rev-parse --short HEAD
for f in $(ls src/*.js src/*/*.js sw.js 2>/dev/null); do node --check $f >/dev/null 2>&1 || echo "FAIL $f"; done; echo checks_done
node tools/design_check.mjs src 2>&1 | tail -c 300
ls vendor/vad-web/dist vendor/vad-web/ort 2>&1 | tr '\n' ' '; echo
timeout 100 node --test tests/voice tests/tiles-status.test.mjs 2>&1 | tail -10
cd /tmp; rm -rf $D; echo cleaned
