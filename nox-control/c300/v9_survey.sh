echo "K1: v9_survey"
N=/workspace/nox
echo "== health"; for p in 18797 8093 8104 18091 8091; do echo "$p $(curl -s -m3 -w ' %{http_code} %{time_total}s' http://127.0.0.1:$p/health | cut -c1-300)"; done
echo "== procs"; ps -eo pid,etimes,pcpu,rss,args | grep -E "voice_service|8093|gigaam|stt|piper|silero" | grep -v grep | cut -c1-220
echo "== supervisor"; grep -rn -B1 -A6 "nox_voice\|nox_stt\|stt" /etc/supervisor/conf.d/*.conf 2>/dev/null | cut -c1-200 | head -40
echo "== files"; ls -la $N/mods/voice_service.py $N/mods/piper_tts.py $N/voice 2>&1 | head -30; find $N -maxdepth 3 -iname "*stt*" -o -maxdepth 3 -iname "*gigaam*" 2>/dev/null | head
echo "== diff deployed vs repo"; diff <(cat $N/mods/voice_service.py) /tmp/none 2>/dev/null | wc -l; md5sum $N/mods/voice_service.py
echo "== cpu"; nproc; uptime; free -g | head -2
echo "== gpu"; nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader
echo "== pip"; for py in $N/voice/venv/bin/python python3; do echo $py; $py -m pip list 2>/dev/null | grep -iE "onnxruntime|piper|torch|gigaam|faster|ctranslate|numpy|silero|sherpa|funasr|openvino"; done
echo "== stt src"; for f in $(grep -l "transcribe" -r $N --include=*.py -s 2>/dev/null | head -5); do echo $f; done
