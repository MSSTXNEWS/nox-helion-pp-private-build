# slot36: ФИКС ПОЛЛЕРА (v2) + инвентарь «найти всё». Идемпотентно, коротко. Обучение OFF.
cd /workspace/nox || exit 0
mkdir -p ops/nox_manager control_reports state
for d in ops ops/nox_manager; do cp -f control_repo/deploy/nox_control_poll.py $d/nox_control_poll.py; done   # петля supervisor подхватит v2 на следующем проходе (python перечитывается)
cp -f control_repo/deploy/nox_all_up.sh ops/nox_all_up.sh; chmod +x ops/nox_all_up.sh
echo "poller v2 установлен $(date -u +%FT%TZ): $(grep -c 'killpg' ops/nox_control_poll.py) killpg"
timeout 200 bash ops/nox_all_up.sh inventory
