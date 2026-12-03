# slot1: ПОЛНЫЙ ЗАПУСК NOX 24/7 (поллер из GitHub). rev7 (fix: VRAM=200 на старте мозга -> консилиум в своде; синк всех модулей; тест Совета)
cd /workspace/nox || exit 0
bash control_repo/deploy/launch_all.sh 2>&1 | tail -70
