#!/bin/bash
export PATH=/workspace/nox/tools/node/bin:$PATH
D=/workspace/nox/state/design_stage/A3; rm -rf $D; mkdir -p $D; cd $D
nice -n 19 ionice -c3 tar xzf /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsA3.tgz || { echo TAR_FAIL; exit 1; }
echo "node $(node -v) files $(find src -type f|wc -l) sha $(sha256sum /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsA3.tgz|cut -c1-16)"
nice -n 19 node p/design_check.mjs src > chk.json; echo "design_check rc=$?"
python3 -c "import json;d=json.load(open('chk.json'));print('ok',d['ok'],'syntax',d['syntax_errors']['total'],'radius_out',d['border_radius']['outside_total'],'important',d['important']['total'],'inline',d['inline_style']['total'])"
fails=0; for f in $(find src -name '*.js') sw.js offline.js; do node --check $f 2>/dev/null || { echo "FAIL $f"; fails=$((fails+1)); }; done; echo "node --check fails=$fails"
python3 -c "import json;json.load(open('manifest.webmanifest'));print('manifest ok')"
echo "== sw revisions"; python3 - <<'P'
import re,json,hashlib,os
s=open('sw.js').read();it=json.loads(re.search(r'__WB_MANIFEST=(\[.*?\]);',s,re.S).group(1))
bad=[];miss=[]
for i in it:
    u=i['url']
    if u.startswith('vendor/'):continue
    if not os.path.isfile(u): miss.append(u);continue
    if hashlib.sha256(open(u,'rb').read()).hexdigest()[:12]!=i['revision']: bad.append(u)
print('entries',len(it),'nonvendor missing',miss[:5],'revision mismatch',bad[:5])
P
echo "== index.html links exist"; grep -oE '(href|src)="\./[^"]+"' index.html | sed -E 's/.*"\.\/(.*)"/\1/' | while read f; do [ -e "$f" ] || [ "${f#vendor/}" != "$f" ] || [ "$f" = config.runtime.js ] || echo "MISSING $f"; done; echo done
echo "== contrast"; sed "s,/tmp/w9,$D," p/contrast_calc.py > p/cc.py; nice -n 19 python3 p/cc.py 2>&1 | grep -c FAIL
