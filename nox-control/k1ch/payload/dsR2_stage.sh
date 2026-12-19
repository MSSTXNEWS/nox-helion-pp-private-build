#!/bin/bash
for N in /workspace/nox/tools/node/bin/node $(ls /opt/nvm/versions/node/*/bin/node 2>/dev/null|tail -1); do [ -x "$N" ] && { export PATH="$(dirname $N):$PATH"; break; }; done
echo "node: $(command -v node) $(node -v 2>&1)"
D=/workspace/nox/state/design_stage/R2; rm -rf $D; mkdir -p $D; cd $D
P=/workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsR2.tgz
nice -n 19 ionice -c3 tar xzf $P || { echo TAR_FAIL; exit 1; }
echo "sha256 tgz: $(sha256sum $P|cut -c1-64)"
echo "files: $(find . -type f|wc -l)"
echo "== design_check"; nice -n 19 node tools/design_check.mjs src > ../R2chk.json; echo rc=$?
python3 -c "import json;d=json.load(open('../R2chk.json'));print('ok',d['ok'],'syntax',d['syntax_errors']['total'],'br_out',d['border_radius']['outside_total'],'imp',d.get('important',{}).get('total'),'inline',json.dumps(d.get('inline_style',{}).get('total')))" 2>&1|tail -2
echo "== node --check"; bad=0; n=0; for f in $(find src tests -name '*.js' -o -name '*.mjs' | sort) sw.js offline.js; do cp $f /tmp/_c.mjs; n=$((n+1)); node --check /tmp/_c.mjs >/dev/null 2>&1 || { echo "FAIL $f"; bad=$((bad+1)); }; done; echo "node-check files=$n fails=$bad"
echo "== tests voice/ai"; nice -n 19 node --test tests/voice/pure.test.mjs 2>&1|grep -E "^# (pass|fail)"; nice -n 19 node --test tests/ai-h11.test.mjs 2>&1|grep -E "^# (pass|fail)"; for f in smoke ctrl hf; do node tests/voice/integration/$f.mjs >/dev/null 2>&1; echo "int $f rc=$?"; done
echo "== contrast (mk-line, nox-line)"; python3 -I tools/mk_line_check.py; echo rc=$?
echo "== refs"; python3 -I tools/refs_check.py; echo rc=$?
echo "== sw precache vs files"; python3 -I - <<'PY'
import re,json,hashlib,os
s=open('sw.js',encoding='utf-8').read();i=json.loads(re.search(r'__WB_MANIFEST=(\[.*?\]);',s,re.S).group(1))
bad=[];miss=[]
for x in i:
    u=x['url']
    if not os.path.isfile(u): miss.append(u); continue
    if hashlib.sha256(open(u,'rb').read()).hexdigest()[:12]!=x['revision']: bad.append(u)
print('entries',len(i),'rev_mismatch',len(bad),bad[:5],'missing(non-vendor)',[m for m in miss if not m.startswith('vendor/')][:5],'missing vendor(not in tgz)',len([m for m in miss if m.startswith('vendor/')]))
print('wasm/onnx in precache:',[x['url'] for x in i if x['url'].endswith(('.wasm','.onnx'))])
PY
echo "== manifest"; python3 -c "import json;json.load(open('manifest.webmanifest'));print('manifest ok')"
