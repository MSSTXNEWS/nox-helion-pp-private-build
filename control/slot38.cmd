# slot38: ЛИСТ 2 — догрузка моделей (hf-mirror, бюджет RAM/диск), освобождение кэша, фоновый загрузчик. Обучение OFF.
cd /workspace/nox || exit 0
timeout 400 bash ops/nox_all_up.sh list2
