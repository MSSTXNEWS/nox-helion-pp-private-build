#!/bin/bash
N=/workspace/nox; P=$N/state/lanes_repo/nox-control/k1ch/payload
cp -n $N/organs/mind/river_dream.py $N/state/k1l/river_dream.py.prev 2>/dev/null
cp $P/k1l_river.py $N/organs/mind/river_dream.py && sha256sum $N/organs/mind/river_dream.py | cut -c1-64
python3 -I -c "import py_compile;py_compile.compile('$N/organs/mind/river_dream.py',doraise=True)" && nice -n 19 python3 $N/organs/mind/river_dream.py
ls -la $N/soul_memfs/facts $N/soul_memfs/dreams $N/state/mind/sleep_phases.json | cut -c1-120
python3 -c "import json;d=json.load(open('$N/soul_memfs/facts/river_facts.json'));print(len(d['facts']),list(d['facts'].items())[:2])" | cut -c1-500
