#!/bin/bash
cd /workspace/nox
echo "== models top (size,path)"; du -sh models/* 2>/dev/null | sort -rh | head -40
echo "== models/cascade17"; ls -la models/cascade17 2>/dev/null | awk '{print $5,$9}' | head -30
echo "== features REGISTRY"; python3 -c "
import json;d=json.load(open('features/REGISTRY.json'));e=d.get('entries',d) if isinstance(d,dict) else d
print(len(e));import collections
print(collections.Counter(str(x.get('status') or x.get('state')) for x in e if isinstance(x,dict)).most_common(8))
print([x.get('name') or x.get('id') for x in e[:25] if isinstance(x,dict)])" 2>&1|cut -c1-700
echo "== inventories"; ls -la state/omni/*.json config/*inventory* config/AS_BUILT* state/*/ready_code_inventory.json 2>/dev/null | awk '{print $5,$9}' | head
python3 - <<'PY'
import json,glob
for f in glob.glob('/workspace/nox/**/ready_code_inventory.json',recursive=True)[:2]+glob.glob('/workspace/nox/**/AS_BUILT_K1.json',recursive=True)[:1]:
    try:
        d=json.load(open(f));print(f,type(d).__name__,list(d)[:12] if isinstance(d,dict) else len(d))
    except Exception as e:print(f,e)
PY
echo "== supervisor not running"; supervisorctl status 2>/dev/null | grep -v RUNNING | cut -c1-90
echo "== web features"; ls features | head -40; ls features/web 2>/dev/null | wc -l
echo "== swap yamls"; ls config/*.yaml | head
echo "== pkg dirs"; ls -d /workspace/nox/pkg* /workspace/nox/vendor* /workspace/nox/node_modules 2>/dev/null | head
