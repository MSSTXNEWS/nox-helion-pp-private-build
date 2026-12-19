#!/bin/bash
D=/workspace/nox/state/design_stage/A; rm -rf $D; mkdir -p $D; cd $D
nice -n 19 ionice -c3 tar xzf /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsA.tgz || { echo TAR_FAIL; exit 1; }
echo "sha256 tgz: $(sha256sum /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsA.tgz|cut -c1-16)"
echo "files: $(find src -type f|wc -l)"
which node python3 git | tr '\n' ' '; echo
echo "== design_check"; nice -n 19 node p/design_check.mjs src > chk.json; echo rc=$?
python3 -c "import json;d=json.load(open('chk.json'));print('ok',d['ok'],'syntax',d['syntax_errors']['total'],'br_out',d['border_radius']['outside_total'],'imp',d.get('important',{}).get('total'))"
echo "== node --check"; for f in src/components/nox-status.js src/components/chart-mirror.js src/tiles-switch.js; do node --check $f; echo "$f rc=$?"; done
echo "== patches reverse-check (tree already patched)"; for p in p/src_*.patch p/tiles-switch.a11y.patch; do git apply -R --check $p; echo "$p rc=$?"; done
echo "== index patches"; cp index.html /tmp/idxA.html; git apply patches/index-tiles-9plus.patch && git apply --check patches/index-wave2-a.patch; echo "index chain rc=$?"; cp /tmp/idxA.html index.html
echo "== contrast"; sed "s,/tmp/w9,$D," p/contrast_calc.py > p/cc.py; nice -n 19 python3 p/cc.py 2>&1 | tail -15
