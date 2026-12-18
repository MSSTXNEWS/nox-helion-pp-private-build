#!/bin/bash
# NOX мега-патч запуска (18.12.2026). Идемпотентно, уважает STOP. Лог: /workspace/nox/channel/mega.log
cd /workspace/nox || exit 1
[ -e channel/STOP ] && { echo STOP; exit 0; }
exec > >(tee -a channel/mega.log) 2>&1
echo "== MEGA $(date -u +%FT%TZ)"
C=/etc/supervisor/conf.d
# A. оптимизатор: scaler пишет resources.v2.json с правами 664 -> UNTRUSTED. umask 022 + права
grep -l 'program:nox_subagents_scaler' $C/*.conf | while read f; do
  grep -q '^umask=' "$f" || sed -i '/^\[program:nox_subagents_scaler\]/a umask=022' "$f"; done
find state/nox_subagents -maxdepth 1 -type f -exec chmod g-w,o-w {} +
# B. фронтенд на :8081 (8080 занят Jupyter)
f=$(grep -l 'program:nox_web_frontend' $C/*.conf | head -1)
if [ -n "$f" ] && ! grep -q NOX_WEB_PORT "$f"; then
  if grep -q '^environment=' "$f"; then sed -i '/program:nox_web_frontend/,/^\[/ s|^environment=|environment=NOX_WEB_PORT="8081",|' "$f"
  else sed -i '/^\[program:nox_web_frontend\]/a environment=NOX_WEB_PORT="8081"' "$f"; fi
fi
supervisorctl reread | tail -1; supervisorctl update | tail -3
supervisorctl restart nox_subagents_scaler nox_web_frontend | tail -2
sleep 45
echo "== STATUS"; supervisorctl status | grep -E 'nox_(web_frontend|subagents|runtime_opt|model|bge|rerank|task_admin)'
echo "== OPT"; cat state/runtime_optimizer/last_receipt.json; echo
echo "== FRONT"; curl -s -m 5 http://127.0.0.1:8081/health | head -c 300; echo
echo "== TUNNEL/CADDY"; grep -A6 -E 'program:nox_web_chat_(tunnel|url)' $C/*.conf | grep -E 'command|environment' | head -4; grep -rn -E '8080|8081' /etc/caddy* $C/caddy.conf 2>/dev/null | head -5
echo "== ORGANS"; for p in 8082 8083 8790 8791 8091 8796; do printf "%s " $p; curl -s -m 4 -o /dev/null -w "%{http_code}\n" http://127.0.0.1:$p/health; done
echo "== DELETED LIST"; head -c 600 channel/synergy37_deleted_list.txt 2>/dev/null
echo "== REGISTRY needs_advisor"; python3 - <<'P'
import json,collections
r=json.load(open('/workspace/nox/state/task_admin/registry.json'))
c=collections.Counter(); a=collections.Counter()
for k,v in r.items():
    if isinstance(v,dict):
        c[v.get('status')]+=1
        if v.get('status')=='needs_advisor': a[str(v.get('advisor') or v.get('required_advisor') or v.get('role'))]+=1
print(dict(c)); print(a.most_common(8))
P
echo "== PROXY"; curl -s -m 5 http://127.0.0.1:8200/v1/models | head -c 120; echo; df -h /workspace | tail -1
echo "== MEGA END"
