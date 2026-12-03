# slot2: докачка ВСЕХ недостающих моделей NOX (10 потоков; stream_ok -> RAM, остальное -> диск). Фоном, резюмируемо, идемпотентно.
cd /workspace/nox || exit 0; mkdir -p logs; nohup setsid timeout 6h bash control_repo/deploy/download_all.sh >> logs/download_all.log 2>&1 < /dev/null &
sleep 3; tail -15 logs/download_all.log
