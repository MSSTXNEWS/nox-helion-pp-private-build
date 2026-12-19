#!/bin/bash
N=/workspace/nox
echo "== vsmoke"; cat $N/state/voice_smoke/smoke.json 2>&1 | head -c 2500; echo; tail -c 600 $N/state/k1v_vsmoke2.txt
echo "== svc/adapters"; ls $N/svc/adapters | head -30
echo "== guard refs"; grep -rIl "models/guard" $N/swap $N/svc $N/ops /etc/supervisor 2>/dev/null | head
echo "== espeak"; $N/venv_pkg/bin/python -c "import phonemizer" 2>&1|tail -1; $N/venv_pkg/bin/python -c "import misaki" 2>&1|tail -1; $N/venv_pkg/bin/python -c "import espeakng_loader" 2>&1|tail -1; ls /usr/lib/x86_64-linux-gnu | grep -i espeak|head -2
