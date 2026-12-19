#!/bin/bash
[ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
P=/workspace/nox/state/lanes_repo/nox-control/k1ch/payload/k1g_patch_web.py
supervisorctl status nox_web_server
python3 $P dry || exit 1
python3 $P || exit 1
supervisorctl restart nox_web_server; sleep 6
supervisorctl status nox_web_server
for r in flow upscale segment submit; do echo $r $(curl -s -m8 -w ' %{http_code}' -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:8081/v7/graphics/$r | head -c 300); done
curl -s -m6 -o /dev/null -w 'status %{http_code}\n' http://127.0.0.1:8081/v7/graphics/status
curl -s -m6 -o /dev/null -w 'root %{http_code}\n' http://127.0.0.1:8081/
