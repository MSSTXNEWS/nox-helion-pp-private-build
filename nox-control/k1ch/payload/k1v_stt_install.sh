set -e
N=/workspace/nox; mkdir -p $N/voice
install -m 644 $N/state/lanes_repo/nox-control/k1ch/payload/k1v_stt_server.py $N/voice/k1v_stt_server.py
sha256sum $N/voice/k1v_stt_server.py
C=/etc/supervisor/conf.d/nox_stt_v1.conf
[ -e $C ] && cp -a $C $C.bak_k1v_$(date +%s)
cat > $C <<'CONF'
[program:nox_stt_v1]
command=nice -n 10 /workspace/nox/venv_pkg/bin/python -I /workspace/nox/voice/k1v_stt_server.py
directory=/workspace/nox/voice
environment=OMP_NUM_THREADS="4",ORT_NUM_THREADS="4"
autostart=true
autorestart=true
startsecs=8
stopasgroup=true
killasgroup=true
redirect_stderr=true
stdout_logfile=/workspace/nox/state/nox_stt_v1.log
stdout_logfile_maxbytes=2MB
stdout_logfile_backups=1
CONF
supervisorctl reread 2>&1 | tail -3
supervisorctl update nox_stt_v1 2>&1 | tail -3
for i in $(seq 1 40); do c=$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8093/health); [ "$c" = 200 ] && break; sleep 2; done
echo health=$c after $((i*2))s; curl -s -m 3 http://127.0.0.1:8093/health; echo
supervisorctl status nox_stt_v1
for f in $N/state/ops/nox-v12-voice-smoke.UiD3AOLR/ru.wav $N/state/ops/nox-wave-media6.88oncVqe/ru-input.wav; do echo "-- direct $f"; curl -s -m 60 -X POST --data-binary @$f http://127.0.0.1:8093/transcribe | head -c 500; echo; done
