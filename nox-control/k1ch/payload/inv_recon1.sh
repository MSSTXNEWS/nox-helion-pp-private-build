#!/bin/bash
cd /workspace/nox
echo "== disk"; df -h /workspace | tail -1; free -g | sed -n 2p
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
echo "== supervisor"; supervisorctl status 2>&1 | cut -c1-110
echo "== swap :8290"; curl -s -m 5 localhost:8290/running | cut -c1-400; curl -s -m 5 localhost:8290/v1/models | head -c 600; echo
echo "== models"; ls /workspace/nox/models 2>&1 | tr '\n' ' '; echo; ls models/judge models/svod models/guard models/cascade17 2>&1 | head -30
echo "== selfheal stop reason"; ls state/*selfheal* logs/*selfheal* 2>/dev/null | head; for f in $(ls -t logs/*selfheal*.log /var/log/supervisor/*selfheal* 2>/dev/null | head -2); do echo "-- $f"; tail -15 $f | cut -c1-250; done
echo "== pkg"; ls pkg | head -40; ls pkg_installed 2>&1 | head -20; ls features | head
echo "== patch"; find /workspace/nox -maxdepth 3 -name 'build_registry*' 2>/dev/null | head
echo "== venvs"; ls -d /workspace/nox/venv* /workspace/venv* 2>/dev/null; which python3 pip3 uv
