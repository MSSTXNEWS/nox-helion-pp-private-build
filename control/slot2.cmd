# slot2: рестарт-цепочка NOX: load_map.json -> hydrate_ram (RAM из карты/диска) -> download_all (докачка недостающего, 10 потоков) -> brain_boot. Фоном, идемпотентно.
cd /workspace/nox || exit 0; mkdir -p logs; nohup setsid bash -c 'timeout 30m bash control_repo/deploy/hydrate_ram.sh; timeout 6h bash control_repo/deploy/download_all.sh' >> logs/download_all.log 2>&1 < /dev/null &
sleep 3; tail -15 logs/download_all.log
