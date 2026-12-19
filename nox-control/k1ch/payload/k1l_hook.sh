#!/bin/bash
# river_dream в расписание сна через cron.d (демон не меняем); окно сна 02:00-06:00 МСК = 23:00-03:00 UTC
N=/workspace/nox
cat > /etc/cron.d/nox_river_dream <<'C'
# NOX river_dream: консолидация фактов + дневник сна (REM выключен). STOP проверяет сам модуль.
30 23 * * * root NOX_ROOT=/workspace/nox nice -n 19 ionice -c3 /usr/bin/python3 /workspace/nox/organs/mind/river_dream.py >> /workspace/nox/logs/river_dream.log 2>&1
30 1 * * * root NOX_ROOT=/workspace/nox nice -n 19 ionice -c3 /usr/bin/python3 /workspace/nox/organs/mind/river_dream.py >> /workspace/nox/logs/river_dream.log 2>&1
C
chmod 644 /etc/cron.d/nox_river_dream; ls -la /etc/cron.d/nox_river_dream; supervisorctl status cron | cut -c1-70
python3 -c "
import json;p='$N/state/mind/sleep_phases.json';d=json.load(open(p));d['schedule']={'cron':'/etc/cron.d/nox_river_dream','utc':['23:30','01:30']};json.dump(d,open(p,'w'),ensure_ascii=False,indent=1);print([ (x['name'],x['enabled']) for x in d['phases']])"
