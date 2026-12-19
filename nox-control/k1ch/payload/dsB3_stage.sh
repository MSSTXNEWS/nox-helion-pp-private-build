#!/bin/bash
for N in /workspace/nox/tools/node/bin/node $(ls /opt/nvm/versions/node/*/bin/node 2>/dev/null|tail -1); do [ -x "$N" ] && { export PATH="$(dirname $N):$PATH"; break; }; done
echo "node: $(command -v node) $(node -v 2>&1)"
D=/workspace/nox/state/design_stage/B3; rm -rf $D; mkdir -p $D; cd $D
nice -n 19 ionice -c3 tar xzf /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsB3.tgz || { echo TAR_FAIL; exit 1; }
echo "sha256 tgz: $(sha256sum /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsB3.tgz|cut -c1-16)"
cd new; echo "files: $(find src -type f|wc -l)"
echo "== design_check"; nice -n 19 node tools/design_check.mjs src > ../chk.json; echo rc=$?
python3 -c "import json;d=json.load(open('../chk.json'));print('ok',d['ok'],'syntax',d['syntax_errors']['total'],'br_out',d['border_radius']['outside_total'],'imp',d.get('important',{}).get('total'))" 2>&1|tail -2
echo "== node --check"; bad=0; for f in $(find src -name '*.js' -newer package.json 2>/dev/null; ls src/ai-*.js src/studio-*.js src/tiles-data.js src/voice/*.js); do cp $f /tmp/_c.mjs; nice -n 19 node --check /tmp/_c.mjs 2>&1|head -2 || true; r=$?; done; for f in src/ai-*.js src/studio-*.js src/tiles-data.js src/voice/*.js src/pages/photo.js; do cp $f /tmp/_c.mjs; node --check /tmp/_c.mjs >/dev/null 2>&1 || { echo "FAIL $f"; bad=$((bad+1)); }; done; echo "node-check fails=$bad"
echo "== tests"; nice -n 19 node --test tests/voice/pure.test.mjs 2>&1|grep -E "^# (pass|fail)"; nice -n 19 node --test tests/ai-h11.test.mjs 2>&1|grep -E "^# (pass|fail)"; for f in smoke ctrl hf; do node tests/voice/integration/$f.mjs >/dev/null 2>&1; echo "int $f rc=$?"; done
echo "== vendor SHA (repo not in tgz): skipped"
echo "== patch chain on base"; cd ../base; git init -q . 2>/dev/null; W=../new/patches/wave2-b
for p in $W/01-*.patch $W/h13/01*.patch $W/h13/02*.patch $W/h13/03*.patch $W/h13/04*.patch $W/h13/05*.patch $W/06-*.patch $W/08-*.patch $W/h15/07*.patch; do git apply $p 2>&1|head -2; echo "$(basename $p) rc=${PIPESTATUS[0]}"; done
