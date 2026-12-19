#!/bin/bash
N=/workspace/nox
for v in venv_pkg venv_k1x_st voice/venv venv_accel venv; do P=$N/$v/bin/python; [ -x $P ] || { echo "$v: no python"; continue; }
echo "== $v $($P -V 2>&1)"; $P - <<'PY' 2>&1 | tr '\n' ' '
import importlib.util as u
print([m for m in ['onnxruntime','onnx_asr','soundfile','numpy','torch','fastembed','model2vec','flashrank','transformers','faster_whisper','kokoro_onnx','librosa','scipy','qwen_tts','sentence_transformers','ctranslate2','turn_detector','onnxruntime_gpu'] if u.find_spec(m)])
PY
echo; done
echo "== ru wavs"; find $N -iname '*.wav' -o -iname '*.flac' -o -iname '*.mp3' 2>/dev/null | grep -v -E 'ten-vad|llama.cpp|node_modules|site-packages' | grep -i -E 'ru|rus|test|sample|example' | head -15
echo "== kokoro"; ls $N/models/voice/kokoro-tts/onnx $N/models/voice/kokoro-tts/voices | head -30
echo "== whisper.cpp"; ls $N/state/k1x_build/whisper.cpp/build/bin 2>&1|head; ls $N/state/k1x_dl 2>&1 | head -20; find $N -maxdepth 4 -name 'whisper-cli' 2>/dev/null|head -3
echo "== mx fw"; ls $N/models/mx/faster-whisper-large-v3-turbo
echo "== smartturn"; ls $N/state/k1x_dl 2>/dev/null| grep -i turn; find $N -iname '*smart*turn*' -maxdepth 5 2>/dev/null|head
echo "== web routes"; grep -n "add_route\|add_get\|add_post\|@routes\|'/v7" $N/web/pkg/server/web_server.py | head -30; wc -l $N/web/pkg/server/web_server.py; sha256sum $N/web/pkg/server/web_server.py
echo "== swap/adapters"; ls $N/swap 2>&1|head -30; find $N -maxdepth 3 -type d -name adapters 2>/dev/null|head
echo "== registry"; python3 -c "import json;d=json.load(open('$N/features/REGISTRY.json'));print(type(d).__name__,len(d), list(d)[:3] if isinstance(d,dict) else d[0])" 2>&1|head -5
