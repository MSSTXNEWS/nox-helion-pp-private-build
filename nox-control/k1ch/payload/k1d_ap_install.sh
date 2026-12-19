#!/bin/bash
# Установка nox_autopilot (исполнитель; единственный писатель lane). Шаги: fetch ветки -> копия файлов -> гейты 444 + sha-пин -> тесты -> supervisor.
# Запуск: git -C /workspace/nox/state/lanes_repo fetch -q origin claude/k1-integration-code && git -C /workspace/nox/state/lanes_repo show FETCH_HEAD:nox-control/k1ch/payload/k1d_ap_install.sh > /tmp/k1d_ap.sh && timeout 170 bash /tmp/k1d_ap.sh [--start]
# Без --start: только установка и тесты (supervisor не трогаем). С --start: reread/update nox_autopilot.
N=/workspace/nox; R=$N/state/lanes_repo; D=$N/state/k1integ_src; PY=$N/venv/bin/python; [ -x $PY ] || PY=python3
{ [ -e /run/nox/STOP ] || [ -e $N/STOP ] || [ -e $N/channel/STOP ]; } && { echo STOP; exit 0; }
mkdir -p $D; git -C $R fetch -q origin claude/k1-integration-code && git -C $R archive FETCH_HEAD nox-control/k1integ | tar -x -C $D || { echo FETCH_FAIL; exit 1; }; S=$D/nox-control/k1integ
echo "== тесты"; (cd $S/autopilot && timeout 100 $PY -W ignore -I tests/test_autopilot.py 2>&1 | tail -3)
mkdir -p $N/ops/autopilot $N/state/autopilot; cp $S/autopilot/nox_autopilot.py $S/autopilot/rails.py $N/ops/autopilot/
for f in organs/swarm/ready_task_gen.py ops/health/health_contract.py ops/health/diag_stopped.py; do [ -e $N/$f ] || { mkdir -p $N/$(dirname $f); cp $S/$f $N/$f; }; done
G=$N/config/autopilot_gates.json; P=$N/config/autopilot_gates.sha256; NEW=$(sha256sum $S/config/autopilot_gates.json | cut -d' ' -f1)
if [ -e $G ] && [ "$(sha256sum $G | cut -d' ' -f1)" != "$NEW" ] && [ "$FORCE" != "1" ]; then echo "GATES_DIFFER: существует другой файл гейтов; перезапись только FORCE=1 по слову владельца"; else
  [ -e $G ] && chmod u+w $G $P 2>/dev/null; cp $S/config/autopilot_gates.json $G; echo $NEW > $P; chmod 444 $G $P; fi
ls -l $G $P; echo "pin=$(cat $P)"; sha256sum $G | cut -c1-64
[ -e $N/state/autopilot/plan.json ] || echo '[]' > $N/state/autopilot/plan.json
echo "== once = 1 РЕАЛЬНЫЙ цикл (health-probe, перезапуск упавших из restart_allow через diag, подача задач)"; NOX_ROOT=$N timeout 120 $PY $N/ops/autopilot/nox_autopilot.py once; cat $N/state/autopilot/status.json | head -c 1500
if [ "$1" = "--start" ]; then
  C=/etc/supervisor/conf.d/nox_autopilot.conf; [ -e $C ] || cp $S/autopilot/nox_autopilot.conf.example $C
  supervisorctl reread 2>&1 | tail -2; supervisorctl update nox_autopilot 2>&1 | tail -2; sleep 45; supervisorctl status nox_autopilot; tail -c 600 $N/state/autopilot/status.json
  echo "откат: supervisorctl stop nox_autopilot; rm $C; supervisorctl reread; supervisorctl update"
fi
