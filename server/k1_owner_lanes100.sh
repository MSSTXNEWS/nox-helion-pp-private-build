#!/bin/bash
# ВЛАДЕЛЕЦ запускает в терминале K1. Поднимает каналы Claude<->K1 с 10 до 100 линий. Копия конфига сохраняется.
set -e
C=/etc/supervisor/conf.d/nox_cl_lanes.conf
cp -a $C $C.bak_$(date +%s)
sed -i 's/CL_LANES="10"/CL_LANES="100"/' $C
grep -o 'CL_LANES="[0-9]*"' $C
supervisorctl reread && supervisorctl update nox_cl_lanes
sleep 8; supervisorctl status nox_cl_lanes
