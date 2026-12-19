#!/bin/bash
D=/workspace/nox/state/design_stage/B; rm -rf $D; mkdir -p $D; cd $D
nice -n 19 ionice -c3 tar xzf /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsB.tgz || { echo TAR_FAIL; exit 1; }
echo "sha256 tgz: $(sha256sum /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsB.tgz|cut -c1-16)"
echo "files: $(find src -type f|wc -l)"; which node git | tr '\n' ' '; echo
echo "== design_check"; nice -n 19 node tools/design_check.mjs src > chk.json; echo rc=$?
python3 -c "import json;d=json.load(open('chk.json'));print('ok',d['ok'],'syntax',d['syntax_errors']['total'],'br_out',d['border_radius']['outside_total'],'imp',d.get('important',{}).get('total'))" 2>&1|tail -2
echo "== node --check"; for f in src/tiles-data.js src/studio-video.js src/studio-hub.js src/ai-stop.js src/ai-moderation.js src/ai-scope.js; do nice -n 19 node --check $f; echo "$f rc=$?"; done
echo "== patches"; for p in patches/wave2-b/01-*.patch patches/wave2-b/03-*.patch patches/wave2-b/pending/02-*.patch; do git init -q . 2>/dev/null; git apply --check $p; echo "$p rc=$?"; done
