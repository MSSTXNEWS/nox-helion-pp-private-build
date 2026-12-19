#!/bin/bash
# A-11..A-15 CPU-пакеты в venv_pkg; бэкап freeze для отката
cd /workspace/nox; P=/workspace/nox/venv_pkg/bin; B=/workspace/nox/swap/conf_backup; mkdir -p $B
$P/pip freeze > $B/venv_pkg_freeze_$(date +%s).txt; echo "freeze_rc=$? lines=$(wc -l < $(ls -t $B/venv_pkg_freeze_*|head -1))"
df -h /workspace | tail -1
nice -n 19 ionice -c3 timeout 500 $P/pip install -q --no-input msgspec==0.23.0 uvloop==0.24.0 hypothesis==6.177.1 nvidia-ml-py==13.620.70 py-spy==0.4.4 gepa==0.1.4 json-repair==0.64.10 zstandard 2>&1 | tail -6 | cut -c1-220
echo "pip_rc=${PIPESTATUS[0]}"
$P/pip list 2>/dev/null | grep -iE '^(msgspec|uvloop|hypothesis|nvidia-ml-py|py-spy|gepa|json.repair|zstandard|instructor|outlines|litellm) '
$P/python -c "import msgspec,uvloop,pynvml,zstandard,json_repair,hypothesis;pynvml.nvmlInit();print('import_ok nvml',pynvml.nvmlDeviceGetCount())" 2>&1 | tail -2
$P/pip check 2>&1 | tail -5 | cut -c1-200
# A-09: nats-server только распаковка (не запуск)
ls /workspace/nox/pkg/002_nats-server | head -5; cat /workspace/nox/pkg/002_nats-server/META.json 2>/dev/null | head -c 400
