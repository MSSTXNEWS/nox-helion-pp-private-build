#!/bin/bash
N=/workspace/nox; cat $N/state/k1l/smoke.tsv; python3 $N/state/lanes_repo/nox-control/k1ch/payload/k1l_reg.py; python3 -c "import json;d=json.load(open('$N/features/REGISTRY.json'));print(len(d['entries']),d['entries'][-1]['name'])"
