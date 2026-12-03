#!/bin/bash
# ComfyUI: клон -> venv -> зависимости -> симлинки весов flux (без копирования). Нет git/сети/места -> HOLD с инструкцией (exit 0). Запуск: :8188.
# Использование: setup_comfy.sh [--start]   (--start поднимает ComfyUI в фоне; в slot7 не используется)
R=${NOX_ROOT:-/workspace/nox}; C=$R/ComfyUI; PORT=${NOX_PORT_COMFY:-8188}; HERE=$(cd "$(dirname "$0")" && pwd)
hold(){ echo "HOLD: $1"; exit 0; }
[ -d "$R" ] || hold "нет $R (сервер NOX не развёрнут)"
if [ ! -f "$C/main.py" ]; then
  command -v git >/dev/null || hold "нет git. Вручную: apt install git; git clone https://github.com/comfyanonymous/ComfyUI $C"
  FREE=$(df -Pk "$R" | awk 'NR==2{print int($4/1048576)}'); [ "${FREE:-0}" -ge 4 ] || hold "мало места: ${FREE}ГБ < 4ГБ (ComfyUI+зависимости)"
  curl -sI --max-time 8 https://github.com >/dev/null 2>&1 || hold "нет доступа к github.com (сеть/прокси). Вручную: git clone https://github.com/comfyanonymous/ComfyUI $C ; затем повторить"
  timeout 600 git clone --depth=1 https://github.com/comfyanonymous/ComfyUI "$C" 2>&1 | tail -2
  [ -f "$C/main.py" ] || hold "git clone не удался (сеть/прокси). Вручную: git clone https://github.com/comfyanonymous/ComfyUI $C ; затем повторить"
fi
PY=$R/venv/bin/python; [ -x "$PY" ] || PY=python3
command -v $PY >/dev/null || hold "нет python"
if [ -f "$C/requirements.txt" ] && ! $PY -c "import torch,aiohttp,yaml,safetensors" 2>/dev/null; then
  # torch не трогаем если уже есть (venv сервера со своей CUDA-сборкой); иначе ставим по requirements
  echo "ставлю зависимости ComfyUI ($PY)"; $PY -m pip install -q -r "$C/requirements.txt" 2>&1 | tail -2
  $PY -c "import torch,aiohttp,yaml,safetensors" 2>/dev/null || hold "зависимости ComfyUI не встали (pip/сеть/torch). Вручную: $PY -m pip install -r $C/requirements.txt"
fi
# симлинки: flux UNet->models/unet, спутники->models/clip,vae (studio.link_models, без копирования)
(cd "$HERE" && NOX_ROOT=$R $PY - <<'PYEOF'
import studio
fx = studio.discover_flux()
if not fx: print("HOLD: flux-весов нет в models/ — симлинкам нечего линковать")
else:
    print("симлинки:", studio.link_models(fx, studio.comfy_dir()), "| нет спутников:", fx["missing"] or "—")
PYEOF
)
if [ "$1" = "--start" ]; then
  curl -s --max-time 3 http://127.0.0.1:$PORT/system_stats >/dev/null && { echo "ComfyUI уже на :$PORT"; exit 0; }
  mkdir -p $R/state; (cd $C && nohup $PY main.py --listen 127.0.0.1 --port $PORT >> $R/state/comfyui.log 2>&1 &) ; echo "ComfyUI запускается на :$PORT (лог state/comfyui.log)"
else echo "OK: ComfyUI готов ($C); запуск: setup_comfy.sh --start или автозапуск в studio.photo()"; fi
exit 0
