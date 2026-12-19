W=/workspace/nox/web/pkg/server/web_server.py
CUR=$(sha256sum $W | cut -d' ' -f1); echo cur=$CUR
/workspace/nox/venv/bin/python -I /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/k1v_ws_patch.py apply 8eca5786553bf6f55d3f65d543d451a42d34c1fd609dc94f1dffbcc4f9954b76 2>&1 | tail -5 || exit 1
grep -q _k1v_voice_status $W || { echo NOT_APPLIED; exit 2; }
supervisorctl restart nox_web_server 2>&1 | tail -2
for i in $(seq 1 20); do c=$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8091/v7/health); [ "$c" != "000" ] && break; sleep 1; done
echo "health=$c after ${i}s"
echo "-- status"; curl -s -m 8 -w '\n%{http_code}\n' http://127.0.0.1:8091/v7/voice/status | head -c 1800
echo "-- subs"; curl -s -m 8 -X POST --data-binary @/workspace/nox/state/ops/nox-wave-media6.88oncVqe/ru-input.wav -H 'Content-Type: audio/wav' -w '\n%{http_code}\n' http://127.0.0.1:8091/v7/subtitles | head -c 600
echo "-- reg"; for u in /api/health /stt/health /v7/health; do echo $u $(curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:8091$u); done
supervisorctl status nox_web_server
