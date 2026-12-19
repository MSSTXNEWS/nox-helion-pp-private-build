N=/workspace/nox
supervisorctl status nox_stt_v1; curl -s -m 3 http://127.0.0.1:8093/health; echo; tail -c 400 $N/state/nox_stt_v1.log
for f in $N/state/ops/nox-v12-voice-smoke.UiD3AOLR/ru.wav $N/state/ops/nox-wave-media6.88oncVqe/ru-input.wav; do echo "-- direct"; curl -s -m 60 -X POST --data-binary @$f http://127.0.0.1:8093/transcribe | head -c 500; echo; done
echo "-- via web /v7/subtitles (current patch)"; curl -s -m 60 -X POST --data-binary @$N/state/ops/nox-wave-media6.88oncVqe/ru-input.wav -H 'Content-Type: audio/wav' -w '\n%{http_code}\n' http://127.0.0.1:8091/v7/subtitles | head -c 800
echo; curl -s -m 8 http://127.0.0.1:8091/v7/voice/status | head -c 300
