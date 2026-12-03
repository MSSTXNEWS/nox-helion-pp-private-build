# slot1: ПОЛНЫЙ ЗАПУСК NOX 24/7 (поллер исполняет из GitHub). rev5 (fix: консилиум последним, не откатывается)
cd /workspace/nox || exit 0
bash control_repo/deploy/launch_all.sh 2>&1 | tail -70
