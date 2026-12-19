#!/bin/bash
export PATH=/workspace/nox/tools/node/bin:$PATH
D=/workspace/nox/state/design_stage/A2; rm -rf $D; mkdir -p $D; cd $D
nice -n 19 ionice -c3 tar xzf /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsA2.tgz || { echo TAR_FAIL; exit 1; }
echo "node: $(node -v 2>&1)"; echo "files: $(find src -type f|wc -l) tgz sha $(sha256sum /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsA2.tgz|cut -c1-16)"
nice -n 19 node p/design_check.mjs src > chk.json; echo "design_check rc=$?"
python3 -c "import json;d=json.load(open('chk.json'));print('ok',d['ok'],'syntax',d['syntax_errors']['total'],'radius_out',d['border_radius']['outside_total'],'important',d.get('important',{}).get('total'),'inline',d.get('inline_style',{}).get('total'))"
for f in sw.js offline.js src/components/nox-status.js src/components/chart-mirror.js src/tiles-switch.js src/shell.js src/scheme.js src/components/nox-notes.js src/components/nox-owner-queue.js src/components/nox-soul-hold.js; do node --check $f; echo "node --check $f rc=$?"; done
python3 -c "import json;json.load(open('manifest.webmanifest'));print('manifest json ok')"
echo "== index chain"; cp index.html /tmp/idxA2.html; git apply patches/index-tiles-9plus.patch && git apply patches/index-wave2-a.patch && git apply --check patches/index-wave2-a-h12-h16-h18.patch; echo "index chain rc=$?"; cp /tmp/idxA2.html index.html
echo "== css parse (node)"; node p/design_check.mjs . 2>/dev/null | python3 -c "import json,sys;d=json.load(sys.stdin);print('css selectors err',d['syntax_errors']['css_selectors']['total'],'brackets',d['syntax_errors']['brackets']['total'])"
echo "== precache files exist"; python3 - <<'P'
import re,os
s=open('sw.js').read();u=re.findall(r'"url":"([^"]+)"',s);print('entries',len(u));m=[x for x in u if not os.path.exists(x.split('?')[0])];print('missing',len(m),m[:8])
P
echo "== contrast"; sed "s,/tmp/w9,$D," p/contrast_calc.py > p/cc.py; nice -n 19 python3 p/cc.py 2>&1 | grep -c FAIL
