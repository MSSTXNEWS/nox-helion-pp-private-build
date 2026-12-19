#!/bin/bash
N=/workspace/nox; A=$N/state/audit_live; P=$N/state/lanes_repo/nox-control/k1ch/payload; mkdir -p $A; cp $P/k1l_Lrows.json $A/Lrows.json
g=$1; [ -z "$g" ] && exit 1
nohup nice -n 19 ionice -c3 /usr/bin/python3 -I $P/k1l_aud.py $g > $A/run_$g.log 2>&1 &
sleep ${2:-5}; wc -l $A/L.tsv 2>/dev/null; tail -3 $A/run_$g.log
