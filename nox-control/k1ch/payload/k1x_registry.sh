#!/bin/bash
N=/workspace/nox; B=$N/swap/conf_backup; T=$(date +%s); P=$N/state/lanes_repo/nox-control/k1ch/payload/k1x_registry_glob.patch
cd $N; ls features/build_registry.py features/REGISTRY.json || exit 1
cp features/build_registry.py $B/build_registry.py.bak_$T; cp features/REGISTRY.json $B/REGISTRY.json.bak_$T
python3 - <<'PY'
import json;d=json.load(open('/workspace/nox/features/REGISTRY.json'));e=d if isinstance(d,list) else d.get('features',d.get('entries',d))
import collections;print('before',len(e),collections.Counter((x.get('status') for x in (e if isinstance(e,list) else e.values()))))
PY
patch -p1 --dry-run < $P && patch -p1 < $P && echo "patch_rc=$?"; sha256sum features/build_registry.py | cut -c1-16
timeout 100 python3 features/build_registry.py 2>&1 | tail -4; echo "build_rc=$?"
python3 - <<'PY'
import json,collections;d=json.load(open('/workspace/nox/features/REGISTRY.json'));e=d if isinstance(d,list) else d.get('features',d.get('entries',d))
print('after',len(e),collections.Counter((x.get('status') for x in (e if isinstance(e,list) else e.values()))))
PY
echo "rollback: cp $B/build_registry.py.bak_$T features/build_registry.py; cp $B/REGISTRY.json.bak_$T features/REGISTRY.json"
