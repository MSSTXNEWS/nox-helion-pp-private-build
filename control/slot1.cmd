# slot1: ПОЛНЫЙ ЗАПУСК NOX 24/7 (исполняется поллером автоматически из GitHub). rev4
cd /workspace/nox || exit 0
bash control_repo/deploy/launch_all.sh 2>&1 | tail -60
