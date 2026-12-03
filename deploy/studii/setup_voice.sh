#!/bin/bash
# #16 Голос: piper + ru_RU мужской (dmitri-medium) + silero-vad + whisper-small. Kokoro остаётся для EN (ставится отдельно, не трогаем).
# Без железа/сети/места -> HOLD с причиной (exit 0, ничего не ломаем). Пути пишутся в $NOX_ROOT/state/voice.env. Обучение не касается.
R=${NOX_ROOT:-/workspace/nox}; M=$R/models; T=$M/tts; V=$M/vad; W=$M/whisper
HF=https://huggingface.co
hold(){ echo "HOLD: $1"; exit 0; }
[ -d "$R" ] || hold "нет $R (сервер NOX не развёрнут; запускать на сервере)"
command -v curl >/dev/null || hold "нет curl"
PY=$R/venv/bin/python; [ -x $PY ] || PY=python3; command -v $PY >/dev/null || hold "нет python"
FREE=$(df -Pk "$R" | awk 'NR==2{print int($4/1048576)}'); [ "${FREE:-0}" -ge 2 ] || hold "мало места: ${FREE}ГБ < 2ГБ"
curl -sI --max-time 8 $HF >/dev/null || hold "нет доступа к huggingface.co (сеть/прокси)"
mkdir -p $T $V $W $R/state
dl(){ [ -s "$2" ] && { echo "есть $2"; return; }; curl -fL --retry 3 -C - -o "$2.part" "$1" && mv "$2.part" "$2" || { echo "ОШИБКА: $1"; ERR=1; }; }
# piper
command -v piper >/dev/null || $PY -m pip install -q piper-tts 2>&1 | tail -1
command -v piper >/dev/null || $PY -c "import piper" 2>/dev/null || { echo "ВНИМАНИЕ: piper не встал (pip piper-tts) — RU-TTS HOLD"; ERR=1; }
PV=$HF/rhasspy/piper-voices/resolve/main/ru/ru_RU/dmitri/medium
dl $PV/ru_RU-dmitri-medium.onnx $T/ru_RU-dmitri-medium.onnx
dl $PV/ru_RU-dmitri-medium.onnx.json $T/ru_RU-dmitri-medium.onnx.json
# Use the same pinned VAD, weights and license as the local speech studio.
SIG_DIR=${NOX_MICRO_DIR:-$M/micro/signals}
VD=${NOX_VAD_MODEL:-$SIG_DIR/silero_vad_16k_op15.onnx}
if [ "$VD" = "$SIG_DIR/silero_vad_16k_op15.onnx" ]; then
    MI="$(dirname "$0")/../razum/install_micro_models.py"
    [ -f "$MI" ] || MI="$R/razum/install_micro_models.py"
    "$PY" "$MI" --groups vad --directory "$SIG_DIR" || ERR=1
elif [ ! -s "$VD" ]; then
    echo "ОШИБКА: заданный NOX_VAD_MODEL отсутствует: $VD"
    ERR=1
fi
$PY -m pip install -q onnxruntime numpy 2>&1 | tail -1
# whisper-small (ggml для whisper.cpp)
dl $HF/ggerganov/whisper.cpp/resolve/main/ggml-small.bin $W/ggml-small.bin
# GigaAM-v3 (RU ASR, приоритет для ru): веса уже в models/big/ai-sage/GigaAM-v3; ставим только python-зависимости (лёгкие, без загрузки весов)
GD=$(find $M -type d -name GigaAM-v3 2>/dev/null | head -1)
if [ -n "$GD" ]; then $PY -m pip install -q transformers torchaudio 2>&1 | tail -1; $PY -c "import transformers" 2>/dev/null || { echo "ВНИМАНИЕ: transformers не встал — GigaAM HOLD, STT откатится на whisper"; ERR=1; }; else echo "ВНИМАНИЕ: GigaAM-v3 не найден в $M — STT ru на whisper"; fi
cat > $R/state/voice.env <<EOV
NOX_GIGAAM_DIR=$GD
NOX_TTS_RU_MODEL=$T/ru_RU-dmitri-medium.onnx
NOX_VAD_MODEL=$VD
NOX_WHISPER_MODEL=$W/ggml-small.bin
NOX_PORT_WHISPER=8300
# EN: Kokoro-82M (onnx) — отдельно, models/**/kokoro*.onnx
EOV
[ -z "$ERR" ] && echo "OK: голос готов, env: $R/state/voice.env" || echo "ЧАСТИЧНО: см. ОШИБКА/ВНИМАНИЕ выше (повторный запуск докачает)"
echo "whisper.cpp server (порт 8300) поднимается отдельно: whisper-server -m \$NOX_WHISPER_MODEL --port 8300 (нужен бинарь; нет -> STT HOLD)"
