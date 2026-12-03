# slot7 (Кодер B): установка студий + реестр каскада + сбор корпуса (TRAIN_OK НЕ создаётся)
echo "== slot7 УСТАНОВКА СТУДИЙ + КАСКАД =="; bash /workspace/nox/control_repo/deploy/studii/install.sh 2>&1 | tail -16
echo "== проба генераторов =="; cd /workspace/nox/control_repo/deploy/studii && python3 probe_gen.py 2>&1 | head -60
