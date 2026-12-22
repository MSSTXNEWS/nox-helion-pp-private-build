#!/bin/bash
ST=/workspace/nox/staging; cd $ST/selfloop
echo "== tuner before"; pgrep -af nox_tuner | grep -v pgrep | head -2
if ! pgrep -f "python3 nox_tuner.py" >/dev/null; then
 ( cd $ST/selfloop && NOX_ROOT=/workspace/nox exec nohup nice -n 19 python3 nox_tuner.py --loop > tuner.log 2>&1 < /dev/null ) > /dev/null 2>&1 < /dev/null &
fi
sleep 8; echo "== tuner after"; pgrep -af "nox_tuner.py" | head -2; tail -5 $ST/selfloop/tuner.log; ls $ST/state/route.json 2>&1
echo "== TURN event types"; curl -s -m 100 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -d '{"conversation_id":"probe_cl_2","text":"Скажи одно слово: готов","message":"Скажи одно слово: готов"}' > /tmp/turn2.txt; python3 - <<'PY'
import json,collections
c=collections.OrderedDict(); last=[]
for l in open('/tmp/turn2.txt'):
    l=l.strip()
    if not l: continue
    try: j=json.loads(l.lstrip('data: '))
    except Exception: c['_raw']=c.get('_raw',0)+1; continue
    t=j.get('t'); c[t]=c.get(t,0)+1
    if t not in ('stage','meta'): last.append(l[:300])
print(dict(c)); print("\n".join(last[:6]))
PY
echo "== 5col page"; grep -oE "(grid-template-columns|columns)[^;]{0,60}" /workspace/nox/web/site/classic/chat.html | head -5; grep -c "блокнот" /workspace/nox/web/site/classic/chat.html /workspace/nox/web/site/operators.html
