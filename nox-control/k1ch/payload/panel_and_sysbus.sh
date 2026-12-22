#!/bin/bash
# панель (новая папка) + обновление nox_sysbus.py (демон сам перезапустится по mtime)
P=$(dirname "$(readlink -f "$0")"); ST=/workspace/nox/staging
cp $P/nox_sysbus.py $ST/selfloop/nox_sysbus.py
bash $P/nox_panel_install.sh | tail -8
sleep 15; python3 - <<'PY'
import json; j=json.load(open("/workspace/nox/web/site/panel/live/sysbus.json")); print("sysbus ver", j.get("nox_sysbus"), "swarm:", json.dumps(j.get("swarm"),ensure_ascii=False)[:400]); print("bus:", json.dumps(j.get("bus"),ensure_ascii=False)[:300])
PY
