# slot43: NOX MEM ARCH — чистка RAM + размещение диск/CPU/RAM/GPU (docs/NOX_COMPUTE_ARCHITECTURE.md). Тело :8104 и каскад не трогаются; GPU-тир в VRAM не включается; обучение OFF.
# Длинное идёт в фоне (nohup setsid), flock state/mem_arch.lock внутри скрипта. Итог: control_reports/mem_arch.txt.
cd /workspace/nox || exit 0
mkdir -p control_reports state
S=control_repo/deploy/nox_mem_arch.py
[ -f "$S" ] || { echo "HOLD: нет $S (git pull ops-activate в control_repo)"; exit 0; }
python3 -m py_compile "$S" || { echo "HOLD: py_compile не прошёл"; exit 0; }
nohup setsid python3 -I "$S" > control_reports/mem_arch.run.log 2>&1 < /dev/null &
for i in $(seq 1 24); do grep -q 'MEM ARCH конец\|уже выполняется' control_reports/mem_arch.run.log 2>/dev/null && break; sleep 5; done
head -c 3500 control_reports/mem_arch.txt 2>/dev/null || echo "mem_arch.txt ещё собирается (фон)"
