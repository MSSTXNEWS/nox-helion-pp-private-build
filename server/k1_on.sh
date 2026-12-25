#!/bin/bash
# Включение: каскад (правка FAST7), свежий веб, самодописание. Запускает владелец.
ROOT=${NOX_ROOT:-/workspace/nox}; R=$ROOT/state/lanes_repo; REF=refs/remotes/cl/apk; cd "$ROOT" || exit 1
F=services/nox_core/nox_v132_true_cascade_brain_synthesizer.py
B="$F.bak_$(date +%s)"; cp -p "$F" "$B" || exit 1
python3 - "$F" <<'PY' || { cp -p "$B" "$F"; echo "КАСКАД: правка не применена"; }
import sys,py_compile
p=sys.argv[1]; s=open(p,encoding='utf-8').read()
if '# FAST7' in s: print('каскад: уже исправлен'); sys.exit(0)
def sub(a,b):
    global s
    assert s.count(a)==1, 'не найдено: '+a[:60]; s=s.replace(a,b)
sub("msg.get('content') or ''","msg.get('content') or (msg.get('reasoning_content') if port == 8122 else '') or ''")
sub("5808, ('lfm2', 'default')","8104, ('nox', 'default')")
sub("'CIP2|ROLE=STRAT|FORMAT=VERDICT=..;KEY=..|NO\\_PROSE', q[:600], 128, 4.5)".replace('\\_','_'),"'CIP2|ROLE=STRAT|FORMAT=VERDICT=..;KEY=..|NO_PROSE', q[:300], 48, 4.5)")
s=s.replace('cpu_lfm_5808','gpu_nox_8104')+'\n# FAST7\n'
open(p,'w',encoding='utf-8').write(s); py_compile.compile(p,doraise=True); print('каскад: правка применена')
PY
up(){ for i in $(seq 1 20); do curl -sf -m 2 http://127.0.0.1:8126/health >/dev/null && return 0; sleep 1; done; return 1; }
supervisorctl restart nox_micro_cortex_8126; up || { cp -p "$B" "$F"; supervisorctl restart nox_micro_cortex_8126; echo "КАСКАД: откат"; }
python3 - <<'PY'
import json,urllib.request
try:
    b=json.dumps({'query':'Как NOX за месяц стать умнее? Причины, риски, план.','force_deep':True}).encode()
    c=json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8126/v1/true_cascade',b,{'Content-Type':'application/json'}),timeout=30))
    print('каскад: веток',len(c.get('branches_used') or []),'из 4, мс',c.get('ms'))
    for k,v in (c.get('branches_diag') or {}).items(): print(' ',k,v.get('ok'),v.get('ms'),v.get('err') or '')
except Exception as e: print('каскад: ошибка',e)
PY
git -C $R show $REF:server/k1_web.sh | bash
git -C $R show $REF:server/k1_selfloop.sh | bash
echo "== ИТОГ"
pgrep -af 'selfloop.py' || echo "самодописание: НЕ работает (причина выше)"
python3 -c 'import jupyter_server_proxy' 2>/dev/null && P=да || P=нет
/opt/instance-tools/bin/python -c 'import jupyter_server_proxy' 2>/dev/null && P=да
jupyter server extension list 2>&1 | grep -qi proxy && P=да
echo "прокси Jupyter: $P"
echo "ССЫЛКА (телефон и ПК, после входа в Jupyter): http://211.245.212.130:40244/proxy/8091/web/citadel-test/index.html"
echo "== КОНЕЦ"
