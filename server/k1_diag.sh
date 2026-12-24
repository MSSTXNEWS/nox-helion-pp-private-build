#!/bin/bash
# Только проверка: службы не перезапускает. Токены не печатает (из конфига берутся лишь две строки).
ROOT=${NOX_ROOT:-/workspace/nox}; C=$ROOT/secrets/drive_media_gdrive.conf; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
echo "== доступ к Диску"; grep -E '^(scope|root_folder_id) *=' "$C" || echo "scope: не задан (полный)"
REM=$(rclone --config "$C" listremotes | head -1)
for p in "INBOX:1LUncMbHw7jA9uJGx3VX5M1y3ZagvnQZe" "BUS_K1:1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH"; do
  out=$(rclone --config "$C" --drive-root-folder-id "${p#*:}" lsf "$REM" --timeout 30s 2>&1); echo "${p%:*}: rc=$? файлов=$(printf '%s' "$out" | grep -c .)"; printf '%s\n' "$out" | head -4; done
echo "== проверки 20"; timeout 90 python3 services/nox_core/nox_v122_meta_patch_factory_20.py all 2>/dev/null | python3 -c '
import json,sys
def walk(o,k=""):
    if isinstance(o,dict):
        if k and (o.get("ok") is False or o.get("passed") is False): print(k, json.dumps(o,ensure_ascii=False)[:200])
        for a,b in o.items(): walk(b,str(o.get("id") or o.get("name") or a))
    elif isinstance(o,list):
        for b in o: walk(b,k)
d=json.load(sys.stdin); print("итог:", d.get("passed"), "/", d.get("total")); walk(d)'
echo "== каскад"; curl -s -m 60 -H 'Content-Type: application/json' -d '{"query":"Сравни две стратегии масштабирования NOX на месяц и дай вердикт.","force_deep":true}' http://127.0.0.1:8126/v1/true_cascade | python3 -c '
import json,sys
d=json.load(sys.stdin); print(d.get("mode"), d.get("branches_used"), d.get("ms"),"мс")
for k,v in (d.get("branches_diag") or {}).items(): print(" ",k,v.get("ok"),v.get("ms"),v.get("err"))'
echo "== КОНЕЦ"
