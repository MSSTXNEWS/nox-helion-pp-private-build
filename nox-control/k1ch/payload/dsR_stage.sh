#!/bin/bash
export PATH="/workspace/nox/tools/node/bin:$PATH"; echo "node $(node -v)"
D=/workspace/nox/state/design_stage/R; rm -rf $D; mkdir -p $D; cd $D
tar xzf /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsR.tgz || { echo TAR_FAIL; exit 1; }
echo "files: $(find src -type f|wc -l)"
echo "== design_check"; nice -n 19 node tools/design_check.mjs src > chk.json; echo rc=$?
python3 -c "import json;d=json.load(open('chk.json'));print('ok',d['ok'],'syntax',d['syntax_errors']['total'],'br_out',d['border_radius']['outside_total'],'imp',d.get('important',{}).get('total'))"
echo "== node --check"; bad=0; for f in $(find src sw.js -name '*.js'); do cp $f /tmp/_r.mjs; node --check /tmp/_r.mjs >/dev/null 2>&1 || { echo "FAIL $f"; bad=$((bad+1)); }; done; echo "fails=$bad"
echo "== tests"; nice -n 19 node --test tests/voice/pure.test.mjs tests/ai-h11.test.mjs 2>&1|grep -E "^# (pass|fail)"; for f in smoke ctrl hf; do node tests/voice/integration/$f.mjs >/dev/null 2>&1; echo "int $f rc=$?"; done
echo "== index refs + sw manifest"; python3 - <<'PY'
import re,json,os
h=open('index.html',encoding='utf8').read(); print('index missing:',[u for u in re.findall(r'(?:href|src)="\./([^"]+)"',h) if u.startswith('src/') and not os.path.exists(u)])
s=open('sw.js',encoding='utf8').read(); m=json.loads(re.search(r'__WB_MANIFEST=(\[.*?\]);',s).group(1))
print('sw entries',len(m),'missing(non-vendor)',[e['url'] for e in m if not os.path.exists(e['url']) and not e['url'].startswith('vendor/')][:5])
PY
