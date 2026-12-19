#!/bin/bash
N=/workspace/nox; V=$N/venv_k1x_st; D=$N/state/k1x_dl
nohup nice -n 19 ionice -c3 bash -c '
[ -d '$V' ] || python3 -m venv '$V'
'$V'/bin/pip install -q --disable-pip-version-check numpy onnxruntime soundfile transformers > '$D'/st_pip.log 2>&1
'$V'/bin/python -I /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/k1x_smartturn.py > '$D'/st_run.log 2>&1
' >/dev/null 2>&1 &
echo started
