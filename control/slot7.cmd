# slot7 (Кодер B): установка студий + реестр каскада + сбор корпуса (TRAIN_OK НЕ создаётся)
echo "== slot7 УСТАНОВКА СТУДИЙ + КАСКАД =="; bash /workspace/nox/control_repo/deploy/studii/install.sh 2>&1 | tail -16
echo "== голос: piper ru + GigaAM deps =="; bash /workspace/nox/control_repo/deploy/studii/setup_voice.sh 2>&1 | tail -8
echo "== рисование: спутники flux (t5xxl/clip_l/ae) =="; bash /workspace/nox/control_repo/deploy/studii/setup_flux.sh 2>&1 | tail -10
echo "== рисование: ComfyUI (клон+venv+симлинки, без запуска) =="; bash /workspace/nox/control_repo/deploy/studii/setup_comfy.sh 2>&1 | tail -10
echo "== проба генераторов (статус: flux+спутники+ComfyUI, GigaAM, piper; генерация не запускается) =="; cd /workspace/nox/control_repo/deploy/studii && python3 probe_gen.py 2>&1 | head -60
echo "== служба студий :8791 (supervisor/nohup) + /health (после setup: flux/GigaAM/piper/ComfyUI статус) =="; bash /workspace/nox/studii/studii_bringup.sh 2>&1 | tail -3; curl -s --max-time 5 http://127.0.0.1:${NOX_STUDII_PORT:-8791}/health | python3 -c 'import sys,json;d=json.load(sys.stdin);print("ready:",d["ready"]);print("HOLD:",d["hold"]);print("training:",d["studios"]["training"]["state"])' 2>&1 | head -4
