#!/bin/bash
N=/workspace/nox; B=$N/swap/conf_backup; cd $N
L=$(ls -t $B/REGISTRY.json.bak_* | head -1); echo "restore from $L"
cp $L features/REGISTRY.json; sha256sum features/REGISTRY.json | cut -c1-16
python3 -c "import json;d=json.load(open('features/REGISTRY.json'));print('entries',len(d if isinstance(d,list) else d.get('features',d)))"
grep -n "replace('/'" features/build_registry.py | cut -c1-230
grep -n "REGISTRY.json" features/build_registry.py | head -4 | cut -c1-160
