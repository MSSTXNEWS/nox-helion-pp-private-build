#!/bin/bash
[ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
P=/workspace/nox/state/lanes_repo/nox-control/k1ch/payload/k1g_patch_web2.py
PY=/workspace/nox/venv_comfy/bin/python
supervisorctl status nox_web_server
python3 $P dry || exit 1
python3 $P || exit 1
supervisorctl restart nox_web_server; sleep 6
supervisorctl status nox_web_server
for r in graphics/flow graphics/upscale graphics/segment music/stems video/render; do echo $r $(curl -s -m8 -w ' %{http_code}' -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:8081/v7/$r | head -c 160); done
curl -s -m6 -o /dev/null -w 'status %{http_code}\n' http://127.0.0.1:8081/v7/graphics/status
curl -s -m6 -o /dev/null -w 'root %{http_code}\n' http://127.0.0.1:8081/
