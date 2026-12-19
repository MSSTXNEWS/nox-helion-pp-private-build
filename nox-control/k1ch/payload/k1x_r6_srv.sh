#!/bin/bash
N=/workspace/nox; P=$N/web/pkg/server
ls -la $P | head -30
grep -rIl "v7/" $P --include=*.py 2>/dev/null | head
supervisorctl status nox_web_server 2>&1 | head -2; grep -A8 'program:nox_web_server' /etc/supervisor/conf.d/*.conf | head -12
python3 - <<'PY'
import json
d=json.load(open('/workspace/nox/features/REGISTRY.json'))
print(type(d).__name__, list(d)[:5] if isinstance(d,dict) else len(d))
it=d if isinstance(d,list) else d.get('features',d)
print(json.dumps(it if not isinstance(it,(list,dict)) else (it[:2] if isinstance(it,list) else dict(list(it.items())[:2])))[:600])
PY
find $N -name health_contract.py -not -path '*/node_modules/*' 2>/dev/null | head -3
