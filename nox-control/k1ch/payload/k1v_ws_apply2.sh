W=/workspace/nox/web/pkg/server/web_server.py; N=/workspace/nox
echo sha_before=$(sha256sum $W|cut -d' ' -f1)
/workspace/nox/venv/bin/python -I $N/state/lanes_repo/nox-control/k1ch/payload/k1v_ws_patch2.py apply 2>&1 | tail -4
grep -q 'K1V2' $W || { echo NOT_APPLIED; exit 2; }
supervisorctl restart nox_web_server 2>&1 | tail -2
for i in $(seq 1 20); do c=$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8091/v7/health); [ "$c" != "000" ] && break; sleep 1; done; echo health=$c
for f in $N/state/ops/nox-wave-media6.88oncVqe/ru-input.wav $N/state/ops/nox-v12-voice-smoke.UiD3AOLR/ru.wav; do echo "-- subs $f"; curl -s -m 60 -X POST --data-binary @$f -H 'Content-Type: audio/wav' -w '\n%{http_code}\n' http://127.0.0.1:8091/v7/subtitles | head -c 600; done
echo "-- garbage"; echo notaudio | curl -s -m 10 -X POST --data-binary @- -w '\n%{http_code}\n' http://127.0.0.1:8091/v7/subtitles | head -c 300
for u in /api/health /stt/health /v7/health /v7/voice/status; do echo $u $(curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:8091$u); done
supervisorctl status nox_web_server nox_stt_v1
echo "== smokes"; cat $N/state/voice_smoke/smartturn_ru3.json 2>&1|head -c 1500; cat $N/state/voice_smoke/piper_ru.json 2>&1|head -c 500; cat $N/state/voice_smoke/guard4b_smoke.json 2>&1|head -c 900; tail -c 300 $N/state/k1v_g4b1.txt
