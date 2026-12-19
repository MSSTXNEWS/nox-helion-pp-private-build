N=/workspace/nox
echo "== conf"; supervisorctl -c /etc/supervisor/supervisord.conf status >/dev/null 2>&1 && echo default_ok; ps aux | grep -m2 '[s]upervisord' | cut -c1-200
C=$(ls -d /etc/supervisor/conf.d 2>/dev/null); echo "confd=$C"; ls /etc/supervisor/conf.d 2>/dev/null | head -5; grep -l nox_web_server -r /etc/supervisor* $N/ops/*.conf 2>/dev/null | head -3
F=$(grep -l "program:nox_web_server" -r /etc/supervisor* 2>/dev/null | head -1); echo F=$F; grep -A12 "program:nox_web_server\]" $F | head -16
echo == registry; python3 - <<'PY'
import json
d=json.load(open('/workspace/nox/features/REGISTRY.json')); e=d['entries']
print(type(e).__name__,len(e)); 
x=e if isinstance(e,list) else list(e.items())
print(json.dumps(x[0],ensure_ascii=False)[:500]); print(json.dumps(x[-1],ensure_ascii=False)[:500]); print(list(d))
PY
echo == smartturn; head -c 1500 $N/state/k1x_dl/smartturn_ru.json
echo == docs tts; grep -rIl -i "qwen3-tts\|Qwen3-TTS" /home/claude/*.md 2>/dev/null | head -5
$N/venv/bin/python -c "import qwen_tts" 2>&1|tail -1; $N/venv_pkg/bin/python -c "import qwen_tts" 2>&1|tail -1; pip list 2>/dev/null | grep -i qwen
ls $N/models/tts $N/models/audio | head -20
