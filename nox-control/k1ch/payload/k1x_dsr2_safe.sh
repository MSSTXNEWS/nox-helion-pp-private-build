#!/bin/bash
# dsR2_stage в отдельной группе процессов, вывод в файл (чтобы зависший node/сервер не держал pipe runner-а)
O=/tmp/dsR2_safe.out; : > $O
setsid bash /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/dsR2_stage.sh > $O 2>&1 < /dev/null &
P=$!
for i in $(seq 1 100); do kill -0 $P 2>/dev/null || break; sleep 1; done
if kill -0 $P 2>/dev/null; then echo "TIMEOUT_KILLED pgid=$P"; kill -TERM -- -$P; sleep 2; kill -KILL -- -$P 2>/dev/null; fi
head -c 5500 $O
