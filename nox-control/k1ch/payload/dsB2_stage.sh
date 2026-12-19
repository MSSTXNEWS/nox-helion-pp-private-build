#!/bin/bash
NODE=$(ls /opt/nvm/versions/node/*/bin/node 2>/dev/null | tail -1); [ -z "$NODE" ] && NODE=$(ls /opt/nvm/*/bin/node 2>/dev/null|tail -1); echo "NODE=$NODE"; [ -n "$NODE" ] && export PATH="$(dirname $NODE):$PATH"
D=/workspace/nox/state/design_stage/B2; rm -rf $D; mkdir -p $D; cd $D
nice -n 19 ionice -c3 tar xzf /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsB2.tgz || { echo TAR_FAIL; exit 1; }
echo "sha256 tgz: $(sha256sum /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsB2.tgz|cut -c1-16)"
cd new; echo "files: $(find src -type f|wc -l)"
echo "== design_check"; nice -n 19 node tools/design_check.mjs src > ../chk.json; echo rc=$?
python3 -c "import json;d=json.load(open('../chk.json'));print('ok',d['ok'],'syntax',d['syntax_errors']['total'],'br_out',d['border_radius']['outside_total'],'imp',d.get('important',{}).get('total'))" 2>&1|tail -2
echo "== node --check new files"; for f in src/tiles-data.js src/studio-video.js src/studio-hub.js src/ai-stop.js src/ai-moderation.js src/ai-scope.js; do nice -n 19 node --check $f; echo "$f rc=$?"; done
for f in src/pages/photo.js; do cp $f /tmp/_p.mjs; node --check /tmp/_p.mjs; echo "$f rc=$?"; done
echo "== patch chain on base"; cd ../base; git init -q . 2>/dev/null
for p in ../new/patches/wave2-b/01-*.patch ../new/patches/wave2-b/h13/01*.patch ../new/patches/wave2-b/h13/02*.patch ../new/patches/wave2-b/h13/03*.patch ../new/patches/wave2-b/h13/04*.patch ../new/patches/wave2-b/h13/05*.patch ../new/patches/wave2-b/06-*.patch ../new/patches/wave2-b/h15/07*.patch ../new/patches/wave2-b/03-index*.patch; do git apply $p 2>&1|head -2; echo "$(basename $p) rc=${PIPESTATUS[0]}"; done
echo "== 02 pending (expected fail w/o 01 order)"; git apply --check ../new/patches/wave2-b/pending/02-*.patch; echo rc=$?
