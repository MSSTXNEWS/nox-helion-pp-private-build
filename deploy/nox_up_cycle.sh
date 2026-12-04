#!/bin/bash
# nox_up_cycle.sh — канал №8: цикл сводного статуса. Каждые ~15 мин: up_status.txt (nox_up_status.sh) -> all_up.txt (nox_all_up.sh report).
# Одиночный экземпляр (flock). Только чтение + лёгкие пробы. Обучение не трогает.
R=/workspace/nox; mkdir -p $R/state $R/control_reports; cd $R || exit 0
exec 9>$R/state/up_cycle.lock; flock -n 9 || exit 0
D=$R/control_repo/deploy
while true; do
  S=$R/ops/nox_up_status.sh; [ -f $S ] || S=$D/nox_up_status.sh
  A=$R/ops/nox_all_up.sh;    [ -f $A ] || A=$D/nox_all_up.sh
  timeout 600 bash $S >/dev/null 2>&1
  timeout 200 bash $A report >/dev/null 2>&1
  sleep 600
done
