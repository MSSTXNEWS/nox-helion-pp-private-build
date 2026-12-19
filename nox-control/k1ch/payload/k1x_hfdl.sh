#!/bin/bash
nohup nice -n 19 ionice -c3 python3 -u /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/k1x_hfdl.py > /workspace/nox/state/k1x_dl/hf_run.log 2>&1 &
echo started
