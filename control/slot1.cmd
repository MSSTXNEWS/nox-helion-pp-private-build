# slot1: ПОЛНЫЙ ЗАПУСК NOX 24/7 (поллер из GitHub). rev6 (fix: install_services без рекурсии, поллер в фоне)
cd /workspace/nox || exit 0
bash control_repo/deploy/launch_all.sh 2>&1 | tail -70
